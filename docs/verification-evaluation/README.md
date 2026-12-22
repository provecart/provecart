# Evaluate ProveCart before integrating

ProveCart compares an independently approved buyer instruction with the exact proposed order, booking, reservation, digital-service charge or invoice. The API supplies a verdict and transaction-bound evidence; the checkout host controls payment and final authorization.

## Reproduce five positive and five negative controls

`evaluate.py` is a standard-library Python client using only the public REST interface. It exercises fictional cart specifications, lodging cancellation, reservation quantity, an exact digital charge identity and invoice payee. It also validates each returned verdict against its exact proposal. No real purchase, payment credential, or customer information is required.

Use an existing authorized rules-only API key and set `PROVECART_API_KEY` securely in your environment. Explicitly select the API endpoint when running:

```sh
python3 evaluate.py --base-url https://api.provecart.com
```

A run creates ten synthetic mandates and performs ten verification checks, which count against the account's allowance. The client also calls the verdict-validation endpoint. See the [public onboarding contract](https://api.provecart.com/agents/onboard) for trial and pilot eligibility. Review the [API specification](https://api.provecart.com/openapi.json) for request and response contracts. A nonzero exit or unavailable check means the evaluation is incomplete; no payment capability is included in the client.

## Measured results, December 22, 2026

The machine-readable `evidence.json` reports the latest synthetic checker results and local HTTP workload. The ten-case client ran successfully from a freshly enrolled isolated trial account. The larger internal stress matrices were designed by four separate LLM sessions and executed by ProveCart's developer. They are self-reported engineering results; the models did not operate the live production checkout path. Independent reviewers can use this client or their own held-out cases. In a real integration, evaluate the service's results in monitoring mode before enforcing decisions, keep the payment authorization independent, and revalidate the exact current subject whenever it changes.

See [purchase safety and integrations](https://provecart.com/purchase-safety), [A2A discovery](https://api.provecart.com/.well-known/agent-card.json) and [MCP tools](https://api.provecart.com/mcp/server-card). The production service accepts explicit owner-authorized workflows.
