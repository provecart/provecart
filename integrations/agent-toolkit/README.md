# ProveCart Agent Toolkit — unofficial reference integrations

A single MIT-licensed npm package that supplies host-bound, pre-payment order
conformity tools for several agent SDKs. These integrations are independent of
the SDK maintainers. No official approval or partnership is implied.

## Install

Install only the SDK you will use alongside the toolkit, for example:

```sh
npm install @provecart/agent-toolkit @mastra/core@1.91.0
```

| SDK | Tested version | Import subpath | Export |
|---|---|---|---|
| OpenAI Agents JS | 0.24.0 | @provecart/agent-toolkit/openai | createOpenAIPaymentTool |
| Mastra | 1.91.0 | @provecart/agent-toolkit/mastra | createMastraPaymentTool |
| Vercel AI SDK | 7.1.15 | @provecart/agent-toolkit/ai-sdk | createAISDKPaymentTool |
| Google ADK JS (experimental) | 2.7.0 | @provecart/agent-toolkit/google-adk | createGoogleADKPaymentTool |
| LlamaIndex TS | 0.12.1 | @provecart/agent-toolkit/llamaindex | createLlamaIndexPaymentTool |

The root export, `createGuardedPayment`, can be used in additional server-side
tool frameworks. All SDK peers are optional and explicitly version-pinned; use
the tested versions or validate your own combination. Google ADK 2.7.0 has six
moderate transitive dependency advisories (gaxios, gcp-metadata, glob, minimatch,
rimraf, uuid); do not treat it as production-ready. Check your own dependency
audit and upstream updates. No high or critical findings in this test audit.

## Important integration contract

Each factory takes the trusted `GuardedPaymentConfig` from `src/core.d.ts`.
Create a fresh instance for one buyer-authorized USD checkout. All payment
and checkout details must come from the host, not the model:

- `apiKey` and `mandateId` are trusted host configuration, never exposed to the LLM.
- `checkoutContext` obtains current merchant, session and cart; `getCheckout`
  returns the authoritative final quote including taxes, shipping and fees.
- `bindMatch` must validate the signed ProveCart verdict token against the
  **exact one-use payment hold**. Never return true unconditionally.
- `captureBoundHold` receives no model arguments. It must atomically
  verify and consume the same exact hold, idempotently. Return sanitized
  results only. If capture is uncertain, reconcile with the provider, do not retry.
- Do not expose raw payment credentials or unguarded payment functions. A
  successful middleware verdict alone is not payment authorization.

Example use (Mastra):
```js
import { Agent } from '@mastra/core/agent';
import { createMastraPaymentTool } from '@provecart/agent-toolkit/mastra';
// hostConfig comes from your trusted checkout and payment infrastructure.
const agent = new Agent({
  id: 'shopper', name: 'shopper', instructions: 'Use the authorized checkout.',
  model: 'openai/gpt-4o',
  tools: { submit_payment: createMastraPaymentTool(hostConfig) }
});
```

For all five SDKs see `test/integrations.test.js` for reproducible fixtures.

## Testing and limitations
Tested on Node 24.24.0. `npm ci && npm run typecheck && npm test`.
53 synthetic automated tests: native tool APIs across all five SDKs,
plus actual OpenAI Runner and Vercel ToolLoopAgent with scripted models.
Tests cover MATCH, BLOCK, REVIEW, outages, failed binding, replay,
extra arguments, linked correction, uncertain capture and concurrent calls.
No real payments, live API credentials or live model calls are involved.
The underlying shared gate is ProveCart's 0.1.0 Agorio conformity package.
An authenticated live verifier test, real gateway binding and security review
are still required before any production deployment. Order conformity only.

SDK references:
- https://openai.github.io/openai-agents-js/guides/tools/
- https://mastra.ai/docs/agents/tools
- https://ai-sdk.dev/docs/ai-sdk-core/tools-and-tool-calling
- https://adk.dev/api-reference/typescript/classes/FunctionTool.html
- https://developers.llamaindex.ai/typescript/framework/modules/agents/tool/
