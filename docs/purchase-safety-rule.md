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

Use the [local checkout mutation proof](../tools/checkout-mutation-proof/README.md) and [offline preflight](../tools/agent-preflight.md) with synthetic inputs. In the mutation proof, a wrong item, changed amount or currency, or stale verification must never reach the simulated payment callback. This tests the developer's integration behavior. Further live tests require operator approval, an authorized transaction, and the actual connected host.

## Agent discovery

- [Agentic Resource Discovery manifest](https://provecart.com/.well-known/ard.json)
- [Public MCP server card](https://provecart.com/.well-known/mcp/server-card.json)
- [Agent-facing documentation](https://provecart.com/agents.md)

The agent operator chooses the verifier and controls permissions and billing. These instructions describe available integration behavior; they do not authorize a purchase, enrollment, data sharing or changes to another agent's settings.
