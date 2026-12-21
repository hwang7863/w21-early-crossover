const endpoints={KOSPI:"stk_bydd_trd",KOSDAQ:"ksq_bydd_trd"};
const START="20261130", END="20190102", CAP=340000000;
const DB_CAP=400000000, RESERVE=5000000;
async function dbSize(db){const r=await db.prepare("SELECT 1").run();const n=r?.meta?.size_after;return Number.isSafeInteger(n)&&n>=0?n:null;}
// Keep the conservative cap until actual D1 allocated size is measured.
const log=x=>console.log(JSON.stringify({event:"w21_backfill",...x}));
function previous(s){const d=new Date(s.slice(0,4)+"-"+s.slice(4,6)+"-"+s.slice(6,8)+"T00:00:00Z");do{d.setUTCDate(d.getUTCDate()-1)}while(d.getUTCDay()===0||d.getUTCDay()===6);return d.toISOString().slice(0,10).replace(/-/g,"");}
async function init(db){
 await db.batch([
 db.prepare("CREATE TABLE IF NOT EXISTS raw_daily (market TEXT NOT NULL, trade_date TEXT NOT NULL, payload TEXT NOT NULL, row_count INTEGER NOT NULL, PRIMARY KEY(market,trade_date)) WITHOUT ROWID"),
 db.prepare("CREATE TABLE IF NOT EXISTS packed_daily (market TEXT NOT NULL, trade_date TEXT NOT NULL, payload BLOB NOT NULL, row_count INTEGER NOT NULL, byte_count INTEGER NOT NULL, PRIMARY KEY(market,trade_date)) WITHOUT ROWID"),
 db.prepare("CREATE TABLE IF NOT EXISTS backfill_cursor (market TEXT PRIMARY KEY, next_date TEXT NOT NULL) WITHOUT ROWID"),
 db.prepare("CREATE TABLE IF NOT EXISTS recent_collection_status (market TEXT NOT NULL, trade_date TEXT NOT NULL, checked_at TEXT NOT NULL, status TEXT NOT NULL, http INTEGER, row_count INTEGER, PRIMARY KEY(market,trade_date)) WITHOUT ROWID"),
 db.prepare("CREATE TABLE IF NOT EXISTS backfill_status (market TEXT PRIMARY KEY, trade_date TEXT NOT NULL, checked_at TEXT NOT NULL, status TEXT NOT NULL, http INTEGER, row_count INTEGER) WITHOUT ROWID"),
 db.prepare("CREATE TABLE IF NOT EXISTS review_dates (market TEXT NOT NULL, trade_date TEXT NOT NULL, reason TEXT NOT NULL, PRIMARY KEY(market,trade_date)) WITHOUT ROWID")]);
}
async function gzip(text){return await new Response(new Blob([text]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer();}
async function gunzip(bytes){return await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();}
async function pack(rows){return await gzip(JSON.stringify(rows));}
// Lossless column layout (research/codec.py w21-cols-v1); null when rows differ in key order.
export function toColumns(rows){
 if(!Array.isArray(rows)||!rows.length)return null;
 const keys=Object.keys(rows[0]);const sig=JSON.stringify(keys);
 if(!rows.every(r=>r&&typeof r==="object"&&!Array.isArray(r)&&JSON.stringify(Object.keys(r))===sig))return null;
 return {format:"w21-cols-v1",keys,cols:keys.map(k=>rows.map(r=>r[k]))};
}
export function fromColumns(o){return o.cols[0].map((_,i)=>Object.fromEntries(o.keys.map((k,j)=>[k,o.cols[j][i]])));}
const COMPACT_AGE_DAYS=90;
// Re-encode one old snapshot per call; verified byte-for-byte on the JSON text before replacing.
export async function compactOne(db,now){
 await db.prepare("CREATE TABLE IF NOT EXISTS compaction_log (market TEXT NOT NULL, trade_date TEXT NOT NULL, status TEXT NOT NULL, before_bytes INTEGER, after_bytes INTEGER, checked_at TEXT NOT NULL, PRIMARY KEY(market,trade_date)) WITHOUT ROWID").run();
 const cutoff=new Date(now-COMPACT_AGE_DAYS*86400000).toISOString().slice(0,10).replace(/-/g,"");
 const raw=await db.prepare("SELECT market,trade_date,payload,row_count FROM raw_daily WHERE trade_date<? AND NOT EXISTS (SELECT 1 FROM packed_daily p WHERE p.market=raw_daily.market AND p.trade_date=raw_daily.trade_date) ORDER BY trade_date LIMIT 1").bind(cutoff).first();
 const x=raw||await db.prepare("SELECT market,trade_date,payload,row_count,byte_count FROM packed_daily p WHERE trade_date<? AND NOT EXISTS (SELECT 1 FROM compaction_log c WHERE c.market=p.market AND c.trade_date=p.trade_date) ORDER BY trade_date LIMIT 1").bind(cutoff).first();
 if(!x)return {status:"compaction_idle"};
 const done=(status,before,after)=>db.prepare("INSERT INTO compaction_log VALUES(?,?,?,?,?,?) ON CONFLICT(market,trade_date) DO UPDATE SET status=excluded.status,before_bytes=excluded.before_bytes,after_bytes=excluded.after_bytes,checked_at=excluded.checked_at").bind(x.market,x.trade_date,status,before,after,new Date(now).toISOString());
 const text=raw?String(x.payload):await gunzip(new Uint8Array(x.payload));
 const before=raw?new TextEncoder().encode(text).byteLength:x.byte_count;
 const parsed=JSON.parse(text);
 if(!Array.isArray(parsed)){await done("already_compact",before,before).run();return {market:x.market,date:x.trade_date,status:"already_compact"};}
 if(parsed.length!==x.row_count)return {market:x.market,date:x.trade_date,status:"compaction_row_mismatch"};
 const canonical=JSON.stringify(parsed);
 const cols=toColumns(parsed);
 let payload=cols?await gzip(JSON.stringify(cols)):null;
 if(payload&&JSON.stringify(fromColumns(JSON.parse(await gunzip(payload))))!==canonical)payload=null;
 if(!payload||payload.byteLength>=before){
  if(!raw){await done(payload?"kept_smaller":"kept_unsupported",before,before).run();return {market:x.market,date:x.trade_date,status:"compaction_kept"};}
  payload=await pack(parsed);
 }
 const write=raw
  ?db.prepare("INSERT OR IGNORE INTO packed_daily VALUES(?,?,?,?,?)").bind(x.market,x.trade_date,payload,x.row_count,payload.byteLength)
  :db.prepare("UPDATE packed_daily SET payload=?,byte_count=? WHERE market=? AND trade_date=? AND row_count=? AND byte_count=?").bind(payload,payload.byteLength,x.market,x.trade_date,x.row_count,x.byte_count);
 const stmts=[write,done("compacted",before,payload.byteLength)];
 if(raw)stmts.push(db.prepare("DELETE FROM raw_daily WHERE market=? AND trade_date=? AND EXISTS (SELECT 1 FROM packed_daily p WHERE p.market=? AND p.trade_date=?)").bind(x.market,x.trade_date,x.market,x.trade_date));
 const res=await db.batch(stmts);
 if(!raw&&!(res?.[0]?.meta?.changes>0))return {market:x.market,date:x.trade_date,status:"compaction_conflict"};
 return {market:x.market,date:x.trade_date,status:"compacted",before,after:payload.byteLength};
}
export async function collect(env, latestDate=null){
 if(!env.DB||!env.KRX_API_KEY){log({status:"missing_binding_or_secret"});return;}
 const db=env.DB;
 const initialSize=await dbSize(db);
 if(initialSize===null||initialSize>=DB_CAP-RESERVE){log({status:"database_size_guard",databaseBytes:initialSize});return;}
 await init(db);
 let used=Number((await db.prepare("SELECT COALESCE(SUM(byte_count),0) AS n FROM packed_daily").first()).n)+Number((await db.prepare("SELECT COALESCE(SUM(length(CAST(payload AS BLOB))),0) AS n FROM raw_daily").first()).n);
 for(const [market,endpoint] of Object.entries(endpoints)){
  let date, outcome;
  const emit=x=>{outcome=x;log(x);};
  try{
   date=latestDate||((await db.prepare("SELECT next_date FROM backfill_cursor WHERE market=?").bind(market).first())?.next_date||START);
   if(date<END){emit({market,status:"range_processed_review_required"});continue;}
   if(used>=CAP){emit({market,date,status:"storage_budget_stop",payloadBytes:used});continue;}
   const advance=latestDate?db.prepare("SELECT 1"):db.prepare("INSERT INTO backfill_cursor(market,next_date) VALUES(?,?) ON CONFLICT(market) DO UPDATE SET next_date=MIN(backfill_cursor.next_date,excluded.next_date)").bind(market,previous(date));
   const old=await db.prepare("SELECT row_count FROM raw_daily WHERE market=? AND trade_date=? UNION ALL SELECT row_count FROM packed_daily WHERE market=? AND trade_date=? LIMIT 1").bind(market,date,market,date).first();
   if(old){await advance.run();emit({market,date,status:"already_saved",rows:old.row_count});continue;}
   const url=new URL("https://data-dbg.krx.co.kr/svc/apis/sto/"+endpoint);url.searchParams.set("basDd",date);
   const res=await fetch(url,{headers:{AUTH_KEY:env.KRX_API_KEY,Accept:"application/json"},redirect:"manual",signal:AbortSignal.timeout(20000)});
   if(!res.ok){emit({market,date,status:"http_error",http:res.status});continue;}
   const rows=(await res.json())?.OutBlock_1;
   if(!Array.isArray(rows)){emit({market,date,status:"unexpected_schema"});continue;}
   if(!rows.length){await db.batch([db.prepare("INSERT OR IGNORE INTO review_dates VALUES(?,?,?)").bind(market,date,"empty_response_check_trading_calendar"),advance]);emit({market,date,status:"empty_needs_review"});continue;}
   if(!rows.every(x=>x&&typeof x==="object"&&!Array.isArray(x)&&String(x.BAS_DD)===date&&typeof x.ISU_CD==="string"&&x.ISU_CD.length>0&&Object.hasOwn(x,"TDD_CLSPRC"))||new Set(rows.map(x=>x.ISU_CD)).size!==rows.length){emit({market,date,status:"unexpected_rows"});continue;}
   const payload=await pack(rows);
   const allocated=await dbSize(db);
   if(allocated===null||allocated+payload.byteLength*2+RESERVE>=DB_CAP){emit({market,date,status:"database_size_guard",databaseBytes:allocated});continue;}
   if(payload.byteLength>1500000||used+payload.byteLength>CAP){emit({market,date,status:"storage_budget_stop",payloadBytes:used});continue;}
   await db.batch([db.prepare("INSERT OR IGNORE INTO packed_daily VALUES(?,?,?,?,?)").bind(market,date,payload,rows.length,payload.byteLength),db.prepare("DELETE FROM review_dates WHERE market=? AND trade_date=?").bind(market,date),advance]);
   used+=payload.byteLength;
   emit({market,date,status:"saved",rows:rows.length,bytes:payload.byteLength,totalPayloadBytes:used,next:previous(date)});
  }catch(e){emit({market,date,status:"collection_error",errorType:e?.name||"Error"});}
  finally{
   if(!latestDate&&date&&outcome){
    try{await db.prepare("INSERT INTO backfill_status VALUES(?,?,?,?,?,?) ON CONFLICT(market) DO UPDATE SET trade_date=excluded.trade_date,checked_at=excluded.checked_at,status=excluded.status,http=excluded.http,row_count=excluded.row_count").bind(market,date,new Date().toISOString(),outcome.status,outcome.http??null,outcome.rows??null).run();}catch(e){log({market,date,status:"diagnostic_write_failed",errorType:e?.name||"Error"});}
   }
   if(latestDate&&date&&outcome){
    try{await db.prepare("INSERT INTO recent_collection_status VALUES(?,?,?,?,?,?) ON CONFLICT(market,trade_date) DO UPDATE SET checked_at=excluded.checked_at,status=excluded.status,http=excluded.http,row_count=excluded.row_count").bind(market,date,new Date().toISOString(),outcome.status,outcome.http??null,outcome.rows??null).run();}catch(e){log({market,date,status:"diagnostic_write_failed",errorType:e?.name||"Error"});}
   }
  }
 }
}
// Use an existing retry slot for failures outside the rotating recent-date window.
export async function retryDate(db, eligible, scheduledTime) {
  const retryBefore = new Date(scheduledTime - 60 * 60 * 1000).toISOString();
  const emptyCutoff = new Date(scheduledTime - 14 * 24 * 60 * 60 * 1000)
    .toISOString().slice(0, 10).replace(/-/g, "");
  const row = await db.prepare(`
    SELECT a.trade_date FROM recent_collection_status a
    WHERE a.trade_date < ? AND a.checked_at <= ?
      AND (
        a.status IN ('collection_error', 'http_error', 'unexpected_schema', 'unexpected_rows')
        OR (a.status = 'empty_needs_review' AND a.trade_date >= ?)
      )
      AND NOT EXISTS (
        SELECT 1 FROM packed_daily p WHERE p.market=a.market AND p.trade_date=a.trade_date
      )
      AND NOT EXISTS (
        SELECT 1 FROM raw_daily r WHERE r.market=a.market AND r.trade_date=a.trade_date
      )
    ORDER BY a.checked_at, a.trade_date
    LIMIT 1
  `).bind(eligible, retryBefore, emptyCutoff).first();
  return row?.trade_date ?? null;
}

export async function selectCollectionDate(event, db) {
  const kst = new Date(event.scheduledTime + 9 * 3600000);
  const minute = kst.getUTCMinutes();
  const hour = kst.getUTCHours();
  const weekday = kst.getUTCDay();
  let eligible = kst.toISOString().slice(0, 10).replace(/-/g, "");
  if (weekday === 0 || weekday === 6 || hour * 60 + minute < 1170) {
    eligible = previous(eligible);
  }

  if (event.cron === "30 10 * * 1-5" || minute === 0) return eligible;
  if (event.cron !== "*/5 * * * *") return null;
  if (minute === 20) return previous(eligible);
  if (minute !== 40) return null;

  if (db) {
    try {
      const pending = await retryDate(db, eligible, event.scheduledTime);
      if (pending) return pending;
    } catch (error) {
      log({status: "retry_queue_unavailable", errorType: error?.name || "Error"});
    }
  }
  let recent = eligible;
  const lag = 2 + Math.floor(event.scheduledTime / 3600000) % 3;
  for (let i = 0; i < lag; i++) recent = previous(recent);
  return recent;
}

export default{
 async fetch(){return new Response("W21 private deployment is not enabled.",{status:403,headers:{"Cache-Control":"no-store","Content-Type":"text/plain; charset=utf-8"}});},
 async scheduled(event,env,ctx){
  const minute=new Date(event.scheduledTime).getUTCMinutes();
  // Collection uses minutes 00/20/40 (KST and UTC minutes match); other five-minute slots compact old data.
  if(event.cron==="*/5 * * * *"&&minute%20!==0&&env.DB){
   ctx.waitUntil(compactOne(env.DB,event.scheduledTime).then(x=>{if(x.status!=="compaction_idle")log(x);}).catch(e=>log({status:"compaction_error",errorType:e?.name||"Error"})));
   return;
  }
  ctx.waitUntil(selectCollectionDate(event,env.DB)
    .then(latest=>collect(env,latest))
    .catch(e=>log({status:"db_error",errorType:e?.name||"Error"})));
 }
};
