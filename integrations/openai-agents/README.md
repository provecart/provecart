# ProveCart x OpenAI Agents SDK — unofficial reference

A developer reference for OpenAI Agents SDK JS 0.24.0, based on the published
ProveCart conformity gate. No OpenAI approval, listing or partnership is implied.

## Run the synthetic tests
Tested with Node 24.24.0. Run `npm ci && npm test`. The ten tests use an actual
SDK Runner with a scripted model and also directly invoke the SDK function tool.
Tracing is disabled and no live model, payment or verification API call occurs.

## Integration
Import `createProveCartPaymentTool` from `src/index.js` and add the returned tool
to the SDK Agent's `tools` array. See `test/payment-tool.test.js` for a runnable
fixture. SDK docs: https://openai.github.io/openai-agents-js/guides/tools/.

The developer must use a fresh instance per trusted buyer-signed mandate and
authoritative USD quote with all taxes, fees and shipping. The host must verify
the signed ProveCart verdict and bind it to the exact one-use payment hold.
`captureBoundHold` must atomically verify and consume that hold idempotently;
it must never accept payment coordinates from the model. Do not grant the
agent direct payment credentials or alternative payment tools. The tool is
zero-argument and performs the check inside its execute handler, even if
directly invoked. It does not process real money independently.

This is an order-conformity reference, not a production payment gateway or
certification. A live API test, a host-specific atomic gateway integration
and deployment security review are still required.
