const endpoints = { KOSPI: "stk_bydd_trd", KOSDAQ: "ksq_bydd_trd" };
export async function probe(env, date) {
  if (!env.KRX_API_KEY) { console.log(JSON.stringify({event:"krx_probe", status:"missing_secret"})); return; }
  for (const [market, endpoint] of Object.entries(endpoints)) {
    try {
      const url = new URL("https://data-dbg.krx.co.kr/svc/apis/sto/" + endpoint);
      url.searchParams.set("basDd", date);
      const res = await fetch(url, {headers:{AUTH_KEY:env.KRX_API_KEY, Accept:"application/json"}, redirect:"error"});
      if (!res.ok) { console.log(JSON.stringify({event:"krx_probe",market,date,http:res.status,status:"http_error"})); continue; }
      const data = await res.json();
      const rows = data.OutBlock_1;
      console.log(JSON.stringify({event:"krx_probe",market,date,http:res.status,status:Array.isArray(rows)&&rows.length?"received":"empty_or_unexpected",rows:Array.isArray(rows)?rows.length:null}));
    } catch {
      console.log(JSON.stringify({event:"krx_probe",market,date,status:"network_or_parse_error"}));
    }
  }
}
export default {
  async fetch() { return new Response("W21 private deployment is not enabled.", {status:403,headers:{"Cache-Control":"no-store","Content-Type":"text/plain; charset=utf-8"}}); },
  async scheduled(event, env, ctx) { ctx.waitUntil(probe(env,"20261130")); }
};
