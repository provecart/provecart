# Connect ProveCart to OpenBot

ProveCart helps agents verify proposed transactions against the customer's confirmed instructions before payment or commitment. It returns MATCH, REVIEW or BLOCK through a hosted API. OpenBot's existing owner approvals and payment controls remain in effect.

## Connect the MCP app

An OpenBot operator can connect ProveCart directly using the existing custom MCP app feature. Follow the current [OpenBot integration guide](https://openbot.run/changelog) and [MCP settings reference](https://github.com/openbot-hub/openbot/blob/main/docs/architecture/integrations.md).

1. In OpenBot, open **Marketplace → Apps → Add custom** and select the remote HTTP MCP connection. In versions that use the earlier labels, open **Apps → Add custom MCP**.
2. Enter the name `ProveCart` and server address `https://api.provecart.com/mcp/provecart`.
3. In the app's secure header configuration, set `X-API-Key` to an authorized ProveCart verification key. Follow the [developer guide](https://provecart.com/developers) to obtain and configure a key if necessary. Never put a key in an agent prompt, URL, or shared document.
4. Save and test the connection. Restrict access to the intended agent using OpenBot's available app permissions. The remote endpoint exposes `provecart_check_order`, `provecart_check_booking`, and `provecart_check_reservation`.

For an agent that needs to check a digital-service charge, subscription, or supplier invoice, add the separate HTTP server `https://api.provecart.com/mcp/spending` with the same authorized header. The tools are `provecart_check_digital_service` and `provecart_check_invoice`. Read the [public spending verification guide](spending-verification.md) for the supported input contract.

## Verify one planned transaction

Give an already-authorized OpenBot agent a genuine planned purchase, travel booking, or reservation and ask:

> Before I commit this transaction, use ProveCart to verify the merchant's proposed transaction against my confirmed instructions. Ask for clarification if mandatory details are missing. Show me the verdict and any discrepancies, then stop before payment or commitment.

An operator can add verification to the actual checkout boundary using the [public checkout guard interface](protocol-compatibility.md). Follow all existing owner approval and payment controls. If verification is required and unavailable, pause. Give the service only necessary authorized transaction information. ProveCart does not capture payment.

## Validation and support

On December 21, 2026, the public MCP discovery responses were checked without credentials, confirming the exact three transaction tools and two spending tools above. The proposed OpenBot marketplace metadata also passed the upstream catalog builder and generated-file check locally. A full authenticated OpenBot runtime session or independent transaction has yet to be confirmed.

See [ProveCart developers](https://provecart.com/developers) and our [integration support thread](https://github.com/provecart/provecart/issues/1) for setup questions.
