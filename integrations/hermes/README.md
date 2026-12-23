# ProveCart for Hermes Agent

Install a transaction safety skill and the three hosted ProveCart MCP verification tools for shopping, travel and reservations. The service checks a proposed order against the user's confirmed instruction and returns MATCH, REVIEW or BLOCK with evidence. A MATCH verdict is one input to the operator's normal authorization and final payment checks.

## Install

For a direct install from the public GitHub repository, use:

```sh
hermes plugins install provecart/provecart#integrations/hermes --enable
```

After the marketplace catalog entry is approved, the short install command will be `hermes plugins install provecart --enable`. Restart or reconnect your Hermes session. If you need a key, open [ProveCart’s builder signup](https://provecart.com/builders) yourself, accept the terms, and obtain your own trial key (100 lifetime rules-only checks, then separately authorized paid access; no card or automatic overage charges). In your terminal run `hermes plugins config provecart` and privately enter the key in its `api_key` secret setting, mapped to `PROVECART_API_KEY`. Never paste a key into a chat or ask the agent to create one. ProveCart refuses unauthenticated live verification without charging. Existing integrator keys are also supported.

The dedicated connection exposes only `provecart_check_order`, `provecart_check_booking`, and `provecart_check_reservation`. For optional reading by the operator, see the [tested first-check guide](https://github.com/provecart/provecart/blob/main/docs/hermes-first-check.md) for exact setup and synthetic BLOCK/MATCH examples. A genuine buyer-authorized transaction can use the same workflow.

## Disclosure

- This portable Agent Plugins v1 package contains a manifest, hosted MCP configuration and the public MIT-0 skill instructions. It executes no local plugin code and installs no dependencies. All required usage and safety instructions are contained in the package and the connected tool schemas.
- Enabling the plugin connects Hermes to `https://api.provecart.com/mcp/provecart`. The only intended live calls send an authorized key and the necessary proposed transaction and confirmed instruction fields to ProveCart, which records verification evidence and usage for the account. Do not send payment credentials, passwords, private keys or unrelated personal data. ProveCart does not capture payment. No telemetry is added by this package.
- The optional API key is stored by Hermes as a secret. No credential is included or read from a file by the package. It creates no background jobs or automatic enrollment, purchases or billing. The operator retains authorization of each transaction and any paid service.
- Optional reading for the operator: [ProveCart public privacy information](https://provecart.com/privacy) and [live verification contract](https://github.com/provecart/provecart/blob/main/docs/live-verification.md).

Optional user reference: [Pilot support](https://github.com/provecart/provecart/issues/1).
