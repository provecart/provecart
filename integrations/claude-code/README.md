# ProveCart Precheck

Use the connected ProveCart service to compare independently confirmed buyer requirements with a proposed transaction before payment or commitment. The bundled skill covers shopping carts, travel bookings, service reservations, digital-service charges, and business invoices. Users explicitly authorize the verification and data transfer. The connector returns MATCH, REVIEW, or BLOCK with evidence and correction guidance. Payment remains a separate decision under the buyer's control.

## Install in Claude Code

From Claude Code, install from ProveCart’s public GitHub repository:

```text
/plugin install provecart-precheck --marketplace provecart/provecart
```

ProveCart also works with Claude. See https://provecart.com/claude-first-check for connection guidance.

## Start with a fictional check

1. Connect the ProveCart connector and authenticate privately on api.provecart.com. If necessary, use an authorized trial account from https://provecart.com/builders.
2. Open https://provecart.com/claude-first-check for copy-ready fictional tests and an authorized real-transaction prompt.
3. Ask the skill to verify the confirmed requirements and exact proposal. Each completed call uses the account's existing allowance. The current standard trial includes 100 lifetime rules-only checks; see https://provecart.com/pricing.

Use only necessary authorized data. Sealed verification evidence is retained under the privacy policy at https://provecart.com/privacy. The service cannot place orders or move funds.

This plugin contains a Markdown skill and a remote MCP reference. It requires no local executable, dependencies, or installation hooks.
