const endpoints={KOSPI:"stk_bydd_trd",KOSDAQ:"ksq_bydd_trd"};
const log=(data)=>console.log(JSON.stringify({event:"krx_probe_v2",...data}));
export async function probe(env,date){
 log({stage:"start",date});
 if(!env.KRX_API_KEY){log({stage:"secret",status:"missing_secret"});return;}
 for(const [market,endpoint] of Object.entries(endpoints)){
  const base={market,date};
  const url=new URL("https://data-dbg.krx.co.kr/svc/apis/sto/"+endpoint);
  url.searchParams.set("basDd",date);
  let res;
  try{res=await fetch(url,{headers:{AUTH_KEY:env.KRX_API_KEY,Accept:"application/json"},redirect:"manual",signal:AbortSignal.timeout(20000)});}
  catch(e){log({...base,stage:"fetch",status:"network_error",errorType:e?.name==="TimeoutError"?"TimeoutError":e?.name==="TypeError"?"TypeError":"OtherError"});continue;}
  const ct=res.headers.get("content-type")||"";
  const format=ct.includes("json")?"json":ct.includes("html")?"html":ct.includes("xml")?"xml":"other";
  log({...base,stage:"http",http:res.status,format});
  if(res.status>=300&&res.status<400){log({...base,stage:"redirect",status:"redirect_blocked"});continue;}
  if(!res.ok)continue;
  let data;try{data=await res.json();}catch{log({...base,stage:"parse",status:"json_error"});continue;}
  const rows=data?.OutBlock_1;
  log({...base,stage:"schema",status:Array.isArray(rows)&&rows.length?"received":"empty_or_unexpected",rows:Array.isArray(rows)?rows.length:null});
 }
}
export default{
 async fetch(){return new Response("W21 private deployment is not enabled.",{status:403,headers:{"Cache-Control":"no-store","Content-Type":"text/plain; charset=utf-8"}});},
 async scheduled(event,env,ctx){ctx.waitUntil(probe(env,"20261130"));}
};
