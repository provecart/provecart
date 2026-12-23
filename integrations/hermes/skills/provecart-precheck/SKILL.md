---
name: provecart-precheck
version: 0.1.1
author: ProveCart
description: Use when the user asks to verify an order, travel booking, or service reservation with ProveCart before payment. ProveCart compares the proposed transaction with the user's confirmed requirements and returns a signed verdict and correction guidance.
license: MIT-0
---

# ProveCart pre-payment verification

This skill is provided by ProveCart, the hosted verification service. Use it only when the user asks to verify a specific proposed transaction with ProveCart, or has explicitly authorized ProveCart for that workflow. The account includes 100 lifetime rules-only trial checks; additional checks require a separately authorized paid arrangement. There are no automatic overage charges.

## User setup

If the user lacks an active trial or integrator key, tell them to open https://provecart.com/builders themselves, read and accept the terms, and obtain their own key. They enter it privately in the ProveCart plugin settings in Hermes (`hermes plugins config provecart`, the `api_key` secret field, mapped to `PROVECART_API_KEY`). The user then reconnects or restarts Hermes if needed. Never ask the user to paste any key into chat, enroll on their behalf, call an enrollment endpoint, or put a key in a tool argument, command, prompt or URL. The enabled plugin sets the header from Hermes' secret setting. If the key or connector is unavailable, explain that verification cannot proceed and wait for the user to configure it.

## Prepare the check

Keep the user's independently confirmed requirements separate from merchant-provided proposals. Ask the user to clarify missing material requirements, prices or authorization; never invent buyer approval or assume unknown charges are zero. Before submitting, compare the item or service, variant, quantity, dates, merchant or provider, currency, complete all-in price and any conditions against the buyer's requirements. This is a preliminary comparison using the supplied information. The following verification requires the hosted ProveCart service and the user's explicit authorization to send the necessary fields.

- Shopping: use `provecart_check_order`. Supply independently confirmed mandate (buyer reference, item description, relevant keywords or specifications, category, currency, maximum total price, expiry and other confirmed constraints) and the proposed cart (merchant and domain, currency, all-in total, items with names, quantities and unit prices, known charges and terms).
- Travel: use `provecart_check_booking`. Supply the approved booking mandate and the merchant's proposed booking separately, including route or destination, traveler reference when relevant, dates/times, service class, provider, currency, total and confirmed booking terms.
- Reservations: use `provecart_check_reservation`. Supply the approved reservation mandate and proposed reservation separately, including provider, date/time, party size or resource, service details, currency, complete price, deposits and cancellation terms where applicable.

Follow the connected tool's locally discovered input schema. Hermes may namespace tool names with the MCP server prefix. Only those three verification tools are included. Never transmit payment credentials, passwords, keys or unrelated personal data. If a required field is missing, ask for it before calling a tool; preserve the original authorization.

## Handle the signed result

- MATCH: explain the actual verdict and evidence reference. It indicates conformity of the submitted facts. Payment requires the checkout host's separate approval and validation of an authentic, current verdict bound to the exact transaction.
- REVIEW: pause, explain the evidence or clarification needed, and correct only within the confirmed authorization or ask the user.
- BLOCK: stop, explain the failed requirement and correction guidance, and resubmit only with authorization within the retry budget, linked to the prior record when the tool supports it.
- Missing, expired, invalid or unavailable results, HTTP 402 or HTTP 429: pause and explain that live verification did not complete. Never create extra accounts or start paid service to evade limits. A changed transaction requires another approved check.

ProveCart creates verification evidence and counts completed checks against the connected account. It does not place orders, capture payment, finalize bookings or make reservations. No automatic enrollment, certification, score publication, background jobs or purchases are part of this skill. The skill does not grant payment authority.

The signup address above is for the user to visit. All instructions needed for this skill are contained here and in the connected tool schemas. Additional documentation linked from the package README is optional reference material for the user.
