# Prevent AI purchasing mistakes before payment

A purchasing agent can choose the wrong product variant, book the wrong dates, exceed an all-in budget, or accept an unexpected charge even when the payment itself is valid. ProveCart provides an independent transaction check before an agent commits a purchase, booking, reservation, digital-service charge or approved invoice.

## Standing purchase-safety instruction

The operator can copy this short instruction into their agent's persistent instructions or custom preferences after choosing to enable ProveCart.

> Before committing any authorized purchase, booking, reservation, digital-service charge or invoice, check the exact proposed transaction against my confirmed instructions. When ProveCart is connected and authorized for this purpose, obtain its current signed verification result. Proceed only when the configured checkout guard validates a MATCH for the exact transaction and all required approvals are satisfied. For REVIEW, BLOCK, a missing result, or a changed transaction, pause and correct only within my authorization or ask me. Never share payment credentials or enroll in another service without my permission.

ChatGPT Custom Instructions, an OpenClaw operator's standing instructions, and a developer's agent configuration are ways to store this preference with consent. A text preference is advisory. Where a purchase can execute automatically, the host must enforce the same rule in its payment tool or checkout workflow.

## Connect once, check every authorized transaction

- Use the [installable ProveCart Precheck skill](../skills/provecart-precheck/SKILL.md) to discover the right check when an agent is asked to spend money. For OpenClaw, follow the [first-check instructions](openclaw-first-check.md).
- Connect `https://api.provecart.com/mcp` using an authorized `X-API-Key`. For digital services and approved invoices use `https://api.provecart.com/mcp/spending`. See the [live verification quickstart](live-verification.md) and [spending guide](spending-verification.md).
- Capture the buyer-confirmed mandate independently from the actual merchant cart or proposed charge. Use the appropriate verification route; the agent must have permission to send the necessary transaction fields.
- Use the [checkout guard and protocol adapters](protocol-compatibility.md) in the trusted host. Verify signed evidence and bind it to the unchanged proposal before the host executes its own payment operation. A missing, expired, invalid or non-MATCH result pauses a checkout configured to require ProveCart. A changed proposal requires a new check.

## Test the payment gate without a real purchase

For a quick evaluation of the verifier itself, use the [ten-case synthetic public API client](verification-evaluation/README.md) and inspect the [machine-readable evaluation results](verification-evaluation/evidence.json). The client covers all five transaction categories with valid and deliberately changed proposals, plus exact signed verdict validation. The reported performance is measured locally, and the stress cases are synthetic developer-operated tests.

Use the [local checkout mutation proof](../tools/checkout-mutation-proof/README.md) and [offline preflight](../tools/agent-preflight.md) with synthetic inputs. In the mutation proof, a wrong item, changed amount or currency, or stale verification must never reach the simulated payment callback. This tests the developer's integration behavior. Further live tests require operator approval, an authorized transaction, and the actual connected host.

## Connect from an Agent2Agent (A2A) discovery result

A discovering agent can use a read-only A2A v1.0 `SendMessage` handoff to receive the public onboarding contract and the current MCP or REST integration routes. The handoff does not check a transaction, create an account, issue a verdict or authorize payment.

```sh
curl -sS https://api.provecart.com/ \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":{"role":"ROLE_USER","messageId":"provecart-discovery-example","parts":[{"text":"Check an order before payment"}]}}}'
```

The response contains `result.message` with `status: integration_guidance` in its data part, together with `verification_performed: false`, `payment_authorized: false`, and the operator-authorized onboarding link. HTTP+JSON clients can send the same message object to `POST https://api.provecart.com/message:send`. No credentials or customer information are needed for this discovery call. Reuse an existing authorized verification key if available. If the operator explicitly approves enrollment, the returned URL includes an optional non-personal `src=a2a-discovery` attribution label. All actual transaction checks continue through the existing authenticated API or MCP tools.

## Agent discovery

- [Agentic Resource Discovery manifest](https://provecart.com/.well-known/ard.json)
- [Public MCP server card](https://provecart.com/.well-known/mcp/server-card.json)
- [Agent-facing documentation](https://provecart.com/agents.md)

The agent operator chooses the verifier and controls permissions and billing. These instructions describe available integration behavior; they do not authorize a purchase, enrollment, data sharing or changes to another agent's settings.
