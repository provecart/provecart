# ProveCart x LangChain (reference integration)

Unofficial integration for LangChain JS 1.6.13. It reuses the publicly published
MIT ProveCart conformity gate, version 0.1.0. No affiliation or endorsement is implied.

## Run the synthetic tests
Tested on Node.js 24.24.0; use a Node version supported by all dependencies.
```sh
npm ci
npm test
```
The fixtures use a scripted LangChain model, merchant quote and verifier response.
No real money, real customer data, or API credentials are used. Nine tests cover
MATCH, BLOCK, REVIEW, unavailable verifier, unsuccessful hold binding, replay,
nonpayment tools, extra payment arguments, and linked correction.

## Install the reference middleware
```sh
npm install @provecart/langchain-conformity langchain @langchain/core
```

## Integration contract
Import `createProveCartMiddleware` from `@provecart/langchain-conformity`. Add the middleware returned from `createProveCartMiddleware` to `createAgent({ middleware: [...] })`.
See the test for a complete runnable example. Configure a unique middleware instance
for exactly one authorized checkout. The SDK's documented middleware API is
https://docs.langchain.com/oss/javascript/langchain/middleware/overview.

The host, not the model, must obtain the buyer's signed ProveCart mandate and authoritative
final checkout quote; include all tax, shipping and fees. The shared verifier is USD-only.
Pass the trusted session/cart callbacks, API key via environment, and a trusted `bindMatch`
callback enforcing the vendor's signed verdict against the exact one-use payment hold.
The agent must have no direct payment credentials or alternate money-moving tools.
Register every payment tool name with this middleware. Each such tool must accept
zero arguments and atomically consume only the gateway-bound hold, idempotently.
A positive middleware verdict alone is not sufficient authorization. Prevent direct
execution paths from bypassing the gateway; the middleware cannot control them.

Production readiness still requires live authenticated verifier testing and a real
host-specific atomic hold/signature verification integration. The reference covers order
conformity only, not arbitrary monetary transfers. No platform listing or approval yet.
