---
name: provecart-precheck
description: Check transaction conformity when the user explicitly requests verification of a proposed shopping cart, travel booking, reservation, digital-service charge, or invoice against their confirmed requirements before payment or commitment.
license: MIT-0
---

# ProveCart pre-payment verification

Use this skill for a user-authorized verification. Confirm the buyer's requirements and the exact proposed transaction separately. If information is missing or ambiguous, ask the user or report that verification cannot yet be completed. Do not guess, expand consent, or change confirmed requirements to make a proposal pass.

## Connect and verify

1. Use the configured ProveCart connector, at https://api.provecart.com/mcp/claude. If it is disconnected, direct the user to the connector's authorization flow and https://provecart.com/claude-first-check. Do not enroll, authenticate, or request a credential on the user's behalf. Keep keys out of chat.
2. Obtain explicit authorization for the data sent to ProveCart and the verification itself. Send the minimum necessary details. Never send payment credentials, passwords, private keys, or unrelated personal information. Evidence is retained under https://provecart.com/privacy. Use invented details when testing.
3. Choose the matching tool: `provecart_check_order` for a shopping cart, `provecart_check_booking` for travel, `provecart_check_reservation` for a service reservation, `provecart_check_digital_service` for a digital charge, or `provecart_check_invoice` for an invoice. Follow the tool's actual input schema. Keep confirmed requirements separate from the proposal.
4. Report the actual tool result, including reasons and applicable corrections. MATCH means the supplied proposal conforms; it does not authorize payment. REVIEW or BLOCK means pause and resolve the stated issue within the buyer's confirmed constraints. If verification is unavailable, say so.
5. Verify a changed proposal again with user authorization. Do not reuse evidence for different transaction contents. Payment, booking, or transfer requires separate user authorization and host controls.

Every completed verification uses the connected account's available allowance. The standard trial currently includes 100 lifetime rules-only checks, without automatic overage charges. Stop on exhausted quota, rate limits, or revoked access. See https://provecart.com/pricing.

## Fictional first check

With the user's permission, try the sample at https://provecart.com/claude-first-check. A matte black kettle under a USD 60 ceiling is proposed at USD 50, then a glossy black variant is proposed at the same price. Each check is separate and no purchase is required. Report the actual tool outcome without claiming a successful result when a tool call fails.
