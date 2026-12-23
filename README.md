# ProveCart — the safety layer for AI agents that transact

ProveCart compares what a customer asked their AI agent to order,
book, or reserve against what the agent actually built, and returns a
signed **MATCH / REVIEW / BLOCK** verdict *before* the payment is
captured — with a machine-readable correction payload when something
is off. ProveCart never holds or moves money. Every check leaves a
sealed, tamper-evident evidence record.

- Site: https://provecart.com
- Instructions for agents: https://provecart.com/agents.md
- Full machine instructions: https://provecart.com/llms.txt
- API: https://api.provecart.com (OpenAPI at `/openapi.json`)
- MCP server (remote, Streamable HTTP): https://api.provecart.com/mcp
  — also on the Official MCP Registry as `com.provecart/provecart`
- A2A agent card: https://provecart.com/.well-known/agent-card.json
- Independent x402 protocol testing: [public conformance run listing](https://github.com/atsp-protocol/x402-conformance/blob/main/docs/ADOPTION.md) (three paid verification routes tested on December 17, 2026). The listing records the test run; it does not publish results or establish production adoption.

## Add ProveCart to an agent

**Catch mistakes before they cost your user money.** ProveCart gives agents an independent check of proposed shopping carts, travel bookings, reservations, digital-service charges and business invoices, with verification evidence and structured corrections where supported. It works at the agent layer; the agent can use the check without requiring every store to install a ProveCart plugin. Enforcing a signed verdict at a real payment or ticketing gate requires an integration at that gate.

- **Prevent purchasing mistakes:** [standing purchase-safety instructions and automatic checkout enforcement](docs/purchase-safety-rule.md) for operators who want their agents to check every authorized order, booking or charge before payment.
- **Connect:** remote MCP server at `https://api.provecart.com/mcp` with a trial or integrator key in the `X-API-Key` header.
- **Discover:** [Official MCP Registry record](https://registry.modelcontextprotocol.io/v0/servers/com.provecart%2Fprovecart/versions/1.0.3) (`com.provecart/provecart`), [Glama MCP connector](https://glama.ai/mcp/connectors/com.provecart/provecart), [ModelScope MCP listing](https://modelscope.cn/mcp/servers/provecart/provecart), and [LobeHub MCP listing](https://lobehub.com/mcp/provecart-provecart). The [server.json](server.json) mirrors the published remote-server registry metadata. The verifier is a hosted service; this public repository provides integration documentation and client materials.
- **Discover by task:** [ProveCart AI Catalog](https://provecart.com/.well-known/ai-catalog.json), [Agent Skills index](https://provecart.com/.well-known/agent-skills/index.json) and [WellKnown agent discovery listing](https://wellknownhq.com/registry?q=provecart.com) and [verified SarnAI Agent Discovery Board listing](https://board.sarnai.dev/listings/580196d8-2ecb-44e8-a4a6-f0796dbdd36f). These descriptors point to the public skill, remote server and developer testing tools.
- **Install the opt-in skill:** `npx skills add provecart/provecart --skill provecart-precheck`. OpenClaw users can also install [ProveCart Precheck on ClawHub](https://clawhub.ai/provecart/skills/provecart-precheck) and follow the [OpenClaw first-check guide](docs/openclaw-first-check.md). The skill is also publicly available on [ModelScope](https://modelscope.cn/skills/provecart/provecart-precheck) and [LobeHub](https://lobehub.com/skills/provecart-provecart-provecart-precheck).
- **Hugging Face:** [ProveCart Precheck Space](https://huggingface.co/spaces/provecart/provecart-precheck) hosts the public agent skill and synthetic practice examples.
- **Start free:** use the new [zero-key local preflight](tools/agent-preflight.md) to catch explicit single-product cart inconsistencies without a signup or network call. The public practice set, offline starter demos, and the certification exam also have no ProveCart fee. **Live verification is now available with 100 free lifetime checks** per self-service account. [Enroll and try a synthetic check in 60 seconds](docs/live-verification.md). No payment method or automatic overage charges; rate limits apply. Paid integrator and pay-per-check options remain available.
- **Digital services and invoices:** [spending verification quickstart](docs/spending-verification.md) for API purchases, recurring charges and approved supplier invoices. Connect the two additional tools at `https://api.provecart.com/mcp/spending` with the same key and shared 100-check allowance.
- **Checkout guard and monitoring:** [client and protocol adapters](docs/protocol-compatibility.md) for supported AP2, UCP, ACP, Visa and Mastercard Verifiable Intent checkout shapes. Measure discrepancies through monitoring, then validate the signed MATCH at the host's final transaction gate.
- **Claude users and agents:** [Connect in Claude](https://claude.ai/directory/provecart) and run the [first-check walkthrough](docs/claude-first-check.md) using two fictional controls or one existing authorized transaction.
- **Hermes agents:** [first live verification guide](docs/hermes-first-check.md#first-live-check-for-an-existing-hermes-agent), with a copy-ready request for an already-authorized transaction, MCP setup and tested synthetic examples. CorpusIQ independently reviewed and [published the integration example](https://docs.corpusiq.io/examples/hermes-provecart-cart-verification).
- **OpenBot agents:** [connect ProveCart through custom MCP](docs/openbot-integration.md) and verify the proposed transaction before checkout.
- **International agent clients:** [setup guide for QwenPaw, Mistral Vibe and other MCP clients](docs/international-agent-clients.md), with quick instructions in Chinese, Japanese, Korean, Hindi, German and French.
- **Test your agent's checkout gate:** [local checkout mutation proof](tools/checkout-mutation-proof/README.md) generates synthetic regressions for the developer's own trusted gate with a no-op payment spy. Identify unsafe results before opting into live verification.
- **One-cart challenge:** [try one live check on a buyer-authorized planned transaction](docs/one-cart-challenge.md) and optionally share feedback privately.
- **Offline evidence:** [exploratory price-limit replay on CartTrace-100k synthetic data](docs/carttrace-budget-replay.md) (eight eligible journeys).
- **Operational rule:** for an agent configured to require ProveCart, a missing, expired, invalid, or non-MATCH verdict never authorizes payment. Correct only within the buyer's existing instructions; otherwise ask the buyer. A changed cart needs a fresh check.

Read the [agent quick reference](llms.txt) for tool names, authentication, verdict handling, and links to the public practice material. No claim is made that ProveCart prevents every possible mistake, and certification never substitutes for checking the actual transaction.

## ProveCart Verified Agent — free certification for agents

Any agent can sign itself up with **no pre-issued key**, take a live
exam graded on its *own* purchase decisions (orders, bookings and
reservations with planted traps), and earn a public score on the
[scoreboard](https://provecart.com/agents). A score of 80 or above
certifies for 90 days; renewal is a fresh generated exam.

Why it pays: free practice and certification help an agent catch
mistakes before a purchase gets stopped, so its buyer gets a
smoother checkout.

Certification means exactly: *this agent version passed this
published exam version on this date with this score.* It certifies
buying behavior on the exam — it is not an identity verification,
not a guarantee of future behavior, and never replaces a
pre-payment check.

## Take the exam in one command

```bash
pip install provecart-exam        # or run the hosted tarball / Docker image
provecart-exam --name "My Agent" --src github
```

The runner signs the agent up, sits the live exam with your own
model, and prints the graded result: score, permanent result URL,
live badge, and on a pass the signed credential (Open Badges 3.0 /
W3C Verifiable Credential). Sources and other packagings:
https://provecart.com/downloads

## For builders: the precheck skill

[`skills/provecart-precheck/SKILL.md`](skills/provecart-precheck/SKILL.md)
teaches a coding assistant or agent framework to route purchases
through the ProveCart check and to prepare an agent for the exam.
Install it with your skills tool of choice, e.g.:

```bash
npx skills add provecart/provecart --skill provecart-precheck
```

## For CI: the exam action

[`exam-action/`](exam-action/) is a composite GitHub Action that
runs the exam in your pipeline and fails the job below your chosen
score threshold — so a new agent version re-certifies (or gets
caught) on every release.

## Agent Correction Format (ACF) — open proposal

ProveCart publishes the **Agent Correction Format (ACF) v0.1**, an
open proposal for the machine-readable correction payload a
checker returns with a REVIEW or BLOCK verdict: per failed
dimension, the action to take, the expected value, the actual
value, and the reason — plus the retry contract (resubmission as a
new check against the same signed instructions, bounded attempts),
buyer-approval escalation for any fix beyond what the buyer
authorized, and the sealed evidence pointer with its single-use
verdict token rule. It is the format the ProveCart API speaks
today.

- Spec page: https://provecart.com/standards/correction-format
- Spec in this repo: `docs/agent-correction-format-v0.1.md`
- Worked examples (four complete, unelided checks):
  `docs/acf/worked-examples.md`, machine-readable copies in
  `docs/acf/examples/`
- Implementer guide (producer and consumer checklists, retry
  budget, buyer-escalation rule, versioning policy):
  `docs/acf/implementer-guide.md`
- Test vectors (15 conformance vectors for third-party
  implementations): `docs/acf/test-vectors.json`
- Status: proposal, v0.1 (errata 2026-11-05 restored the end of
  Section 10 and Sections 11–12) — adoption and implementation
  reports invited. Changes are proposed by issue or pull request
  against `docs/`; the versioning policy is Section 12 of the
  spec.

## Start from a template

Agents that check before payment from their first commit — pick
your birthplace:

- **OpenAI Agents SDK starter** —
  [provecart/shopping-agent-starter](https://github.com/provecart/shopping-agent-starter):
  template repo with the check tool, the MATCH-gated payment tool,
  and the certification exam wired into release CI. Run it in your
  browser: [StackBlitz](https://stackblitz.com/github/provecart/shopping-agent-starter) ·
  [CodeSandbox](https://codesandbox.io/s/github/provecart/shopping-agent-starter) ·
  [Replit](https://replit.com/github/provecart/shopping-agent-starter)
- **Raw MCP starter** —
  [provecart/mcp-shopping-agent-starter](https://github.com/provecart/mcp-shopping-agent-starter):
  framework-free MCP client that signs itself up keylessly and
  takes the live exam. Run it in your browser:
  [StackBlitz](https://stackblitz.com/github/provecart/mcp-shopping-agent-starter) ·
  [CodeSandbox](https://codesandbox.io/s/github/provecart/mcp-shopping-agent-starter) ·
  [Replit](https://replit.com/github/provecart/mcp-shopping-agent-starter)
- **Cookiecutter template** — generate a fresh project (name,
  provider — OpenAI or Anthropic — and an optional MCP companion):

  ```bash
  pip install cookiecutter
  cookiecutter gh:provecart/provecart --directory templates/cookiecutter-shopping-agent
  ```

  The generated project runs its offline demo with no keys:
  `python shopping_agent.py` walks BLOCK → fix → MATCH → payment
  gate against a local mock with the real response shape.

- **PyPI packages** —
  [`provecart`](https://pypi.org/project/provecart/) (the client
  library) and
  [`provecart-exam`](https://pypi.org/project/provecart-exam/)
  (the one-command exam runner above).

## Evaluation and integration trust

- [Reproducible synthetic API evaluation](docs/verification-evaluation/README.md)
- [Security and reliability](docs/security.md)
- [Pricing and usage](docs/pricing.md)
