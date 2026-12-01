// Fail closed: no market data or credentials exposed by this scaffold.
export default {
  async fetch() {
    return new Response("W21 private deployment is not enabled.", {
      status: 403,
      headers: {"Cache-Control":"no-store","Content-Type":"text/plain; charset=utf-8"}
    });
  }
};
