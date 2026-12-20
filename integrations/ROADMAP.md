# ProveCart integration rollout

## Compatibility evidence (2026-12-19)

| Platform | Reference | Test evidence | Distribution status |
|---|---|---|---|
| Agorio | `integrations/agorio` | 27 automated tests | public npm; Agorio issue #97 open |
| LangChain JS | `integrations/langchain` | 9 automated tests + types | public npm; listing submission needs manual GitHub access |
| OpenAI Agents JS | `integrations/openai-agents` and shared toolkit | 10 prior tests; shared toolkit also tests native tool and Runner | npm accepted toolkit publication; registry processing; no listing |
| Mastra | `integrations/agent-toolkit` | native tool tests | npm accepted toolkit publication; registry processing |
| Vercel AI SDK | `integrations/agent-toolkit` | native tool and ToolLoopAgent tests | npm accepted toolkit publication; registry processing |
| Google ADK JS | `integrations/agent-toolkit` | native tool tests | experimental; moderate upstream dependency advisories |
| LlamaIndex TS | `integrations/agent-toolkit` | native tool tests | npm accepted toolkit publication; registry processing |
| CrewAI | `integrations/python-agent-tools` | native tool tests | repository install |
| Agno | `integrations/python-agent-tools` | native tool tests | repository install |
| PydanticAI | `integrations/python-agent-tools` | native tool and TestModel agent tests | repository install |

The shared JavaScript suite contains 53 tests and the Python suite 38 tests.
Previous independent suites contain 27 + 9 + 10 tests. These are synthetic
checks, not evidence of paid transactions, live authenticated API testing,
official endorsement, or production readiness.

## Next stage: commercial checkout platforms

Steelyard, AgentPOS, NVIDIA Retail Agentic Commerce, Norce, Crossmint,
Composio, ElizaOS, Coinbase AgentKit, Nevermined, and PayPal are candidates.
Prioritize those that can expose an authoritative final quote and a trusted
pre-payment atomic hold or equivalent enforcement boundary, and are compatible
with a buyer-signed mandate. Do not treat protocol compatibility or sandbox
examples as a partnership. Request maintainer feedback through their published
contribution paths; avoid generic unsolicited issues on unrelated repos.

## Release gates

- Verify the publicly available JS toolkit; npm accepted the authenticated publication.
- Optionally publish Python tools to PyPI once a ProveCart account is available.
- Submit Agorio update and LangChain community listing through authorized GitHub.
- Run authenticated synthetic ProveCart API checks with an authorized test key.
- Validate real gateway exact one-use hold, replay/idempotency, and failure states.
- Check dependency advisories and fix upstream issues before production.
