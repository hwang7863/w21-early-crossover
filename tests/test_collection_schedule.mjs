import { DatabaseSync } from "node:sqlite";
import assert from "node:assert/strict";
import test from "node:test";
import { selectCollectionDate } from "../src/index.js";

const event = (iso, cron = "*/5 * * * *") => ({ cron, scheduledTime: Date.parse(iso) });

test("selects the latest eligible day after 19:30 Korea time", async () => {
  const cron = "30 10 * * 1-5";
  assert.equal(await selectCollectionDate(event("2026-12-03T10:30:00Z", cron)), "20261203");
  assert.equal(await selectCollectionDate(event("2026-12-07T10:00:00Z")), "20261204");
  assert.equal(await selectCollectionDate(event("2026-12-05T11:00:00Z")), "20261204");
  assert.equal(await selectCollectionDate(event("2026-12-03T10:35:00Z")), null);
});

test("uses a recovery slot for overdue errors even outside the rotating dates", async () => {
  const db = new DatabaseSync(":memory:");
  db.exec(`
    CREATE TABLE recent_collection_status (market, trade_date, checked_at, status);
    CREATE TABLE packed_daily (market, trade_date);
    CREATE TABLE raw_daily (market, trade_date);
    INSERT INTO recent_collection_status VALUES
      ('KOSPI', '20261102', '2026-11-02T12:00:00.000Z', 'empty_needs_review'),
      ('KOSPI', '20261117', '2026-11-18T12:00:00.000Z', 'http_error'),
      ('KOSPI', '20261119', '2026-11-19T12:00:00.000Z', 'collection_error'),
      ('KOSPI', '20261202', '2026-12-03T11:20:00.000Z', 'collection_error');
    INSERT INTO packed_daily VALUES ('KOSPI', '20261117');
  `);
  const d1 = {
    prepare(sql) {
      return { bind(...params) {
        return { async first() { return db.prepare(sql).get(...params); } };
      } };
    },
  };
  try {
    assert.equal(await selectCollectionDate(event("2026-12-03T11:40:00Z"), d1), "20261119");
    db.exec("INSERT INTO raw_daily VALUES ('KOSPI', '20261119')");
    assert.equal(
      await selectCollectionDate(event("2026-12-03T11:40:00Z"), d1),
      await selectCollectionDate(event("2026-12-03T11:40:00Z")),
    );
    assert.equal(await selectCollectionDate(event("2026-12-03T11:20:00Z"), d1), "20261202");
  } finally {
    db.close();
  }
});
