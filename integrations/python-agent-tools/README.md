# ProveCart Python agent reference tools

Unofficial MIT reference integrations for CrewAI 1.15.54, Agno 3.3.5 and
PydanticAI 2.83.0. Tested on Python 3.12.16 and HTTPX 0.28.1. No platform
endorsement or partnership is implied.

## Install from PyPI (once the release is published)
```sh
pip install "provecart-agent-tools[crewai]==0.1.0"
# Replace crewai with agno or pydantic for the other adapters.
```

## Install from this directory
```sh
pip install ".[crewai]"  # or .[agno], .[pydantic]
```

| Framework | Import |
|---|---|
| CrewAI | from provecart_agents.crewai import create_crewai_payment_tool |
| Agno | from provecart_agents.agno import create_agno_payment_tool |
| PydanticAI | from provecart_agents.pydantic_ai import create_pydantic_payment_tool |

Pass trusted configuration to the factory and register the returned tool with
your agent. The tool takes zero model arguments. The factory accepts:
- `api_key`, `mandate_id` (host-only)
- `get_snapshot()` returning trusted merchant domain, session ID and cart items:
  `{"merchant":"fixture.invalid","sessionId":"s","items":[{"productId":"shirt","name":"Blue shirt","quantity":1,"unit_price":25}]}`
- `get_checkout(snapshot)` returning authoritative checkout quote with
  `sessionId`, `merchant: {name, domain}`, `items` (productId, name, quantity,
  unit_price and optional variant/category/brand), `currency: "USD"`,
  `total_price`, `tax`, `shipping`, and `fees`.
- `bind_match(binding)`: host verifies the signed verdict against the exact
  one-use payment hold (mandate/cart hash/record/token/session/quote).
- `capture_bound_hold()`: host atomically verifies and consumes the same hold,
  idempotently; returns sanitized result. Never reconstruct payment from model args.

Set up a fresh instance per buyer-authorized checkout. This reference performs
one attempt only, even on failure; BLOCK or REVIEW stops for buyer review.
It does not implement the JS linked-correction loop. Explicitly handle uncertain
capture by reconciling with the payment provider, not retrying.
Do not expose unguarded money-moving tools or payment credentials to the agent.
The trusted host gateway must enforce the exact approved authorization itself.
Production requests use TLS, a fixed endpoint, timeout and no redirects.

## Reproduce verification
```sh
python -m venv .venv
source .venv/bin/activate
pip install ".[test]"
OTEL_SDK_DISABLED=true AGNO_TELEMETRY=false CREWAI_DISABLE_TELEMETRY=true python -m unittest discover -s tests -v
```

38 synthetic tests include native CrewAI and Agno tool invocation,
PydanticAI TestModel agent runtime, matching and nonmatching orders,
outages, bad hold binding, quote mutation, malformed verdict, malformed arguments,
concurrent calls, replay and uncertain capture. Tests use HTTPX MockTransport
and no actual model, payment or live verifier requests.

This is a reference implementation, not a production payment gateway or
certification. Authenticated live API testing, real hold binding, dependency
security review and deployment review are required before production use.
