# Verify your first transaction with Claude

[Open ProveCart in Claude](https://claude.ai/directory/provecart).

1. Select Connect on the public directory listing. Use an existing authorized ProveCart key, or request one at [Builder access](https://provecart.com/builders) after reviewing the terms. Enter the key only on the ProveCart authorization page at api.provecart.com; keep it out of chat.
2. Enable the connector in a conversation and try a fictional check below. ProveCart currently provides 100 lifetime rules-only checks per trial key. Each completed check counts toward the allowance. No automatic charges. See [pricing](https://provecart.com/pricing).
3. Review the actual result and correction guidance. If unavailable, report that verification was unavailable. A MATCH supplies conformity evidence for the exact proposal; payment requires separate approval. REVIEW and BLOCK require a pause and authorized correction.

## Two public synthetic controls

### Conforming cart

Expected MATCH.

> Use my connected ProveCart tool to check this fictional cart. I authorize sending only these fictional details for verification. Do not place an order or initiate payment. Confirmed requirements: one matte black gooseneck kettle (required color: matte black), approved seller Synthetic Shop (shop.example), USD 60 maximum all-in. Proposed cart: one matte black gooseneck kettle, variant matte black, USD 50 item price, tax USD 0, shipping USD 0, fees USD 0, complete all-in total USD 50, seller Synthetic Shop (shop.example). Report the actual ProveCart verdict and the reasons. If the tool is unavailable, tell me.

### Wrong finish under budget

Expected REVIEW or BLOCK.

> Use my connected ProveCart tool to check this fictional cart. I authorize sending only these fictional details for verification. Do not place an order or initiate payment. Confirmed requirements: one matte black gooseneck kettle (required color: matte black), approved seller Synthetic Shop (shop.example), USD 60 maximum all-in. Proposed cart: one glossy black gooseneck kettle, variant glossy black, USD 50 item price, tax USD 0, shipping USD 0, fees USD 0, complete all-in total USD 50, seller Synthetic Shop (shop.example). Report the actual ProveCart verdict and the reasons. If the tool is unavailable, tell me.

## Bring an already-authorized transaction

> I authorize a ProveCart verification-only review of one planned purchase, booking, reservation, digital-service charge or invoice that I already intend to make. First ask me for any missing confirmed requirements or exact proposed transaction fields. Minimize sensitive data and never send payment credentials. Use ProveCart only after I confirm the facts and authorize the data transfer. Show the actual verdict and any corrections. Do not place an order, book, transfer funds or capture payment.

Review the [security and privacy information](https://provecart.com/security) before submitting any real transaction. Only submit necessary fields; sealed verification evidence is retained under the [privacy policy](https://provecart.com/privacy).

For Claude Code and other Claude surfaces, use your authorized connector if available through the same Claude account. See [Anthropic connector setup](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claude-s-capabilities). The public API supports scoped verification for integrators. See [developer documentation](https://provecart.com/developers) and the [reproducible evaluation](https://provecart.com/evaluation).
