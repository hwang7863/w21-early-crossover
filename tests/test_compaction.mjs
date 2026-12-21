import { DatabaseSync } from "node:sqlite";
import assert from "node:assert/strict";
import test from "node:test";
import { gzipSync, gunzipSync } from "node:zlib";
import { compactOne, toColumns, fromColumns } from "../src/index.js";

// Minimal D1-like adapter over node:sqlite (BLOBs come back as Uint8Array).
function d1(db) {
  const wrap = (sql, params = []) => ({
    bind: (...p) => wrap(sql, p),
    first: async () => db.prepare(sql).get(...params.map(conv)) ?? null,
    run: async () => ({ meta: { changes: Number(db.prepare(sql).run(...params.map(conv)).changes) } }),
  });
  const conv = v => (v instanceof ArrayBuffer ? new Uint8Array(v) : v);
  return {
    prepare: sql => wrap(sql),
    async batch(list) { const out = []; db.exec("BEGIN"); try { for (const s of list) out.push(await s.run()); db.exec("COMMIT"); } catch (e) { db.exec("ROLLBACK"); throw e; } return out; },
  };
}
const rows = n => Array.from({ length: n }, (_, i) => ({ BAS_DD: "20250102", ISU_CD: "A" + i, ISU_NM: "종목" + (i % 7), TDD_CLSPRC: String(1000 + i), LIST_SHRS: "1,000,000" }));
const NOW = Date.parse("2026-12-21T00:00:00Z");
function setup() {
  const db = new DatabaseSync(":memory:");
  db.exec(`CREATE TABLE raw_daily (market TEXT, trade_date TEXT, payload TEXT, row_count INTEGER, PRIMARY KEY(market,trade_date));
    CREATE TABLE packed_daily (market TEXT, trade_date TEXT, payload BLOB, row_count INTEGER, byte_count INTEGER, PRIMARY KEY(market,trade_date));`);
  return db;
}

test("column layout roundtrips and rejects mixed key order", () => {
  const r = rows(30);
  assert.deepEqual(fromColumns(toColumns(r)), r);
  assert.equal(toColumns([{ a: 1, b: 2 }, { b: 2, a: 1 }]), null);
});

test("old packed snapshot is replaced losslessly and smaller; recent one untouched", async () => {
  const db = setup();
  const old = rows(400), recent = rows(50);
  const p1 = gzipSync(JSON.stringify(old)), p2 = gzipSync(JSON.stringify(recent));
  db.prepare("INSERT INTO packed_daily VALUES(?,?,?,?,?)").run("KOSPI", "20250102", p1, old.length, p1.length);
  db.prepare("INSERT INTO packed_daily VALUES(?,?,?,?,?)").run("KOSPI", "20261218", p2, recent.length, p2.length);
  const r = await compactOne(d1(db), NOW);
  assert.equal(r.status, "compacted");
  const got = db.prepare("SELECT payload,byte_count FROM packed_daily WHERE trade_date='20250102'").get();
  assert.ok(got.byte_count < p1.length);
  const obj = JSON.parse(gunzipSync(got.payload));
  assert.equal(obj.format, "w21-cols-v1");
  assert.equal(JSON.stringify(fromColumns(obj)), JSON.stringify(old));
  assert.equal((await compactOne(d1(db), NOW)).status, "compaction_idle");
  assert.equal(db.prepare("SELECT byte_count FROM packed_daily WHERE trade_date='20261218'").get().byte_count, p2.length);
});

test("old raw snapshot moves to packed and raw row is removed", async () => {
  const db = setup();
  const old = rows(100);
  db.prepare("INSERT INTO raw_daily VALUES(?,?,?,?)").run("KOSDAQ", "20240105", JSON.stringify(old), old.length);
  assert.equal((await compactOne(d1(db), NOW)).status, "compacted");
  assert.equal(db.prepare("SELECT COUNT(*) n FROM raw_daily").get().n, 0);
  const got = db.prepare("SELECT payload,row_count FROM packed_daily").get();
  assert.equal(JSON.stringify(fromColumns(JSON.parse(gunzipSync(got.payload)))), JSON.stringify(old));
});

test("mixed-key snapshot is kept as is", async () => {
  const db = setup();
  const odd = [{ BAS_DD: "1", ISU_CD: "A" }, { ISU_CD: "B", BAS_DD: "1" }];
  const p = gzipSync(JSON.stringify(odd));
  db.prepare("INSERT INTO packed_daily VALUES(?,?,?,?,?)").run("KOSPI", "20230102", p, 2, p.length);
  assert.equal((await compactOne(d1(db), NOW)).status, "compaction_kept");
  assert.deepEqual(Buffer.from(db.prepare("SELECT payload FROM packed_daily").get().payload), p);
});
