# ProveCart for Hermes Agent

Install a transaction safety skill and the three hosted ProveCart MCP verification tools for shopping, travel and reservations. The service checks a proposed order against the user's confirmed instruction and returns MATCH, REVIEW or BLOCK with evidence. A MATCH verdict is one input to the operator's normal authorization and final payment checks.

## Install

For a direct install from the public GitHub repository, use:

```sh
hermes plugins install provecart/provecart#integrations/hermes --enable
```

After the marketplace catalog entry is approved, the short install command will be `hermes plugins install provecart --enable`. Restart or reconnect your Hermes session. In plugin settings, set the optional `PROVECART_API_KEY` secret. [Get an authorized free trial key](https://github.com/provecart/provecart/blob/main/docs/live-verification.md) (25 lifetime rules-only checks, no card or automatic overage charges). ProveCart refuses unauthenticated live verification without charging. Existing integrator keys are also supported.

The dedicated connection exposes only `provecart_check_order`, `provecart_check_booking`, and `provecart_check_reservation`. The separate public certification program is optional. See the [tested first-check guide](https://github.com/provecart/provecart/blob/main/docs/hermes-first-check.md) for exact setup and synthetic BLOCK/MATCH examples. A genuine buyer-authorized transaction can use the same workflow.

## Disclosure

- This portable Agent Plugins v1 package contains a manifest, hosted MCP configuration and the public MIT-0 skill instructions. It executes no local plugin code and installs no dependencies. Optional offline preflight requires separately acquiring the public utility and running it with the operator's permission.
- Enabling the plugin connects Hermes to `https://api.provecart.com/mcp/provecart`. The only intended live calls send an authorized key and the necessary proposed transaction and confirmed instruction fields to ProveCart, which records verification evidence and usage for the account. Do not send payment credentials, passwords, private keys or unrelated personal data. ProveCart does not capture payment. No telemetry is added by this package.
- The optional API key is stored by Hermes as a secret. No credential is included or read from a file by the package. It creates no background jobs or automatic enrollment, purchases or billing. The operator retains authorization of each transaction and any paid service.
- [ProveCart public privacy information](https://provecart.com/privacy) and [live verification contract](https://github.com/provecart/provecart/blob/main/docs/live-verification.md).

[Public skill source](https://github.com/provecart/provecart/tree/main/skills/provecart-precheck) · [Pilot support](https://github.com/provecart/provecart/issues/1).
