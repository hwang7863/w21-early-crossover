const endpoints={KOSPI:"stk_bydd_trd",KOSDAQ:"ksq_bydd_trd"};
const log=x=>console.log(JSON.stringify({event:"w21_storage_test",...x}));
export async function collect(env,date){
 if(!env.DB||!env.KRX_API_KEY){log({status:"missing_binding_or_secret"});return;}
 try{
 await env.DB.prepare("CREATE TABLE IF NOT EXISTS raw_daily (market TEXT NOT NULL, trade_date TEXT NOT NULL, payload TEXT NOT NULL, row_count INTEGER NOT NULL, PRIMARY KEY(market,trade_date)) WITHOUT ROWID").run();
 for(const [market,endpoint] of Object.entries(endpoints)){
  try{
   const old=await env.DB.prepare("SELECT row_count FROM raw_daily WHERE market=? AND trade_date=?").bind(market,date).first();
   if(old){log({market,date,status:"already_saved",rows:old.row_count});continue;}
   const url=new URL("https://data-dbg.krx.co.kr/svc/apis/sto/"+endpoint);
   url.searchParams.set("basDd",date);
   const res=await fetch(url,{headers:{AUTH_KEY:env.KRX_API_KEY,Accept:"application/json"},redirect:"manual",signal:AbortSignal.timeout(20000)});
   if(!res.ok){log({market,date,status:"http_error",http:res.status});continue;}
   const rows=(await res.json())?.OutBlock_1;
   if(!Array.isArray(rows)||!rows.length||!rows.every(x=>x&&typeof x==="object")){log({market,date,status:"empty_or_unexpected"});continue;}
   const payload=JSON.stringify(rows);
   if(new TextEncoder().encode(payload).length>1500000){log({market,date,status:"payload_limit"});continue;}
   await env.DB.prepare("INSERT OR IGNORE INTO raw_daily(market,trade_date,payload,row_count) VALUES(?,?,?,?)").bind(market,date,payload,rows.length).run();
   const saved=await env.DB.prepare("SELECT row_count FROM raw_daily WHERE market=? AND trade_date=?").bind(market,date).first();
   log({market,date,status:saved?.row_count===rows.length?"saved":"verification_failed",rows:saved?.row_count??0});
  }catch(e){log({market,date,status:"collection_error",errorType:e?.name||"Error"});}
 }
 }catch(e){log({status:"db_error",errorType:e?.name||"Error"});}
}
export default{
 async fetch(){return new Response("W21 private deployment is not enabled.",{status:403,headers:{"Cache-Control":"no-store","Content-Type":"text/plain; charset=utf-8"}});},
 async scheduled(event,env,ctx){ctx.waitUntil(collect(env,"20261130"));}
};
