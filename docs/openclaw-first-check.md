# Your first ProveCart verification in OpenClaw

Already installed [ProveCart Precheck on ClawHub](https://clawhub.ai/provecart/skills/provecart-precheck)? You can connect the live verifier to an existing OpenClaw agent and check one transaction the buyer has already authorized for verification. An operator must explicitly approve enrollment, data submission and any later payment in the usual workflow. No purchase is needed just to test the connection.

## 1. Connect your existing agent

Review the [live verification guide](live-verification.md) and [current enrollment terms](https://api.provecart.com/agents/onboard). Reuse a verification key if your operator already has one. If the operator expressly approves a new enrollment and accepts the terms, use the onboarding request described in the guide, optionally with `src=clawhub` for aggregate referral attribution. Enrollment returns the key once; store it using your trusted Gateway secret mechanism or service environment as `PROVECART_API_KEY`. Keep it out of chat, the workspace, and public config. The [OpenClaw environment reference](https://docs.openclaw.ai/gateway/configuration/environment-variables) explains how to configure secrets for the Gateway.

In OpenClaw's Control UI, go to **Settings → MCP**. Add a Streamable HTTP server called `provecart` with URL `https://api.provecart.com/mcp/provecart`. Use the scoped config editor to add the `X-API-Key` header via the environment placeholder. Alternatively, merge this entry into your existing `openclaw.json` configuration. Preserve any other servers and agent settings.

```json
{
  "mcp": {
    "servers": {
      "provecart": {
        "url": "https://api.provecart.com/mcp/provecart",
        "transport": "streamable-http",
        "headers": {"X-API-Key": "${PROVECART_API_KEY}"}
      }
    }
  }
}
```

Run `openclaw mcp doctor provecart --probe` from the OpenClaw installation that owns the configuration to check connectivity. The dedicated endpoint exposes `provecart_check_order`, `provecart_check_booking`, and `provecart_check_reservation`. Tool discovery does not perform a verification or enroll an account. If the tools are missing, check the [OpenClaw MCP setup reference](https://docs.openclaw.ai/tools/mcp), the active agent's tool access, and whether your Gateway has the authorized key. Never grant wider tool permissions just to work around a refusal.

## 2. Try it on your next planned transaction

With an existing buyer-authorized cart, booking, or reservation, paste this request into your OpenClaw agent:

> Before I commit this transaction, use the appropriate ProveCart tool to compare the merchant's actual proposal with my confirmed instructions. Keep those two inputs separate. If anything is missing or changed, ask me before continuing. Send only the minimum authorized transaction details and show the verification verdict. Stop before payment or booking confirmation.

A genuine `MATCH`, `REVIEW`, or `BLOCK` result is a completed verification. A `MATCH` can be used to continue only after the host validates its signature, freshness, and binding to the actual transaction and satisfies all required buyer approvals. For `REVIEW`, `BLOCK`, an unavailable check, or an expired or invalid result, pause and ask or correct within existing authorization. Never submit payment credentials. For a synthetic example before using real data, see [the existing demo](live-verification.md#one-mcp-call-with-an-existing-key-no-repository-checkout).

To check digital services and invoices, use the same authorized key with a separate connection to `https://api.provecart.com/mcp/spending`. Read the [spending guide](spending-verification.md) for the two tools and required approved mandates.

## Need help?

If your agent cannot find the tools or you want help mapping the transaction fields, use the [public integration support thread](https://github.com/provecart/provecart/issues/1). Include only the project name and a sanitized integration question. The public [one-cart challenge](one-cart-challenge.md) describes how to test an already-authorized real proposal and optionally report the result without sharing customer data. An account registration, a completed check, and a completed purchase are distinct events.
