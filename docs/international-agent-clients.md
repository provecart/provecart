# ProveCart for agent builders worldwide

Check an agent's proposed purchase, booking or reservation against the buyer's confirmed instructions before the agent commits. ProveCart offers signed MATCH, REVIEW and BLOCK verdicts through a public REST API and remote MCP service. Its self-service trial includes 100 lifetime rules-only live checks, with no payment method or automatic overage charges. Signup and rate limits apply.

The following setup recipes use the documented client configuration formats. The configuration examples have been syntax-checked; live integration testing with these specific clients is pending.

## QwenPaw / 千问智能助手

QwenPaw supports importing existing external skills. With the operator's permission, open **Settings → Skills → Add Skill → Upload via URL**, then use the [ProveCart Precheck skill](https://clawhub.ai/provecart/skills/provecart-precheck), or add it to the shared skill pool from the CLI:

```sh
qwenpaw skills install https://clawhub.ai/provecart/skills/provecart-precheck --pool
```

Assign the skill to the intended agent workspace after reviewing its instructions. Alternative import URLs are the [ModelScope skill listing](https://modelscope.cn/skills/provecart/provecart-precheck) and [GitHub SKILL.md](https://github.com/provecart/provecart/blob/main/skills/provecart-precheck/SKILL.md). See QwenPaw's [skill import guide](https://qwenpaw.agentscope.io/docs/skills/).

For authorized live verification, follow the [trial quickstart](live-verification.md) to obtain an agent's own trial credential, then use QwenPaw's documented remote MCP configuration. Replace the placeholder in your private configuration with your own credential and keep it out of prompts and source control.

```json
{
  "mcpServers": {
    "provecart": {
      "transport": "streamable_http",
      "url": "https://api.provecart.com/mcp",
      "headers": { "X-API-Key": "YOUR_OWN_TRIAL_KEY" }
    }
  }
}
```

See QwenPaw's [MCP guide](https://qwenpaw.agentscope.io/docs/mcp/).

中文：在支付或确认预订前，将用户已明确授权的预算、币种、商品或服务与实际订单进行核对。试用额度为 25 次在线验证，无需绑卡。遇到 REVIEW 或 BLOCK 时暂停，只有当前有效、与本次交易绑定的 MATCH 才能进入已有的授权流程。安装、注册及发送交易数据均须获得授权。

## ModelScope MS-Agent / 魔搭智能体

MS-Agent documents a ModelScope skill URL as an accepted entry under `skills.path` in `agent.yaml`. An operator who has opted in can add the published skill to the intended agent configuration:

```yaml
skills:
  path:
    - https://modelscope.cn/skills/provecart/provecart-precheck
```

Merge the entry into the agent's existing skill paths and review the instructions before enabling it. See the [MS-Agent skill configuration documentation](https://github.com/modelscope/ms-agent/blob/main/ms_agent/skill/README.md). The [ModelScope MCP listing](https://modelscope.cn/mcp/servers/provecart/provecart) also provides direct-client connection instructions for our existing remote service. This setup follows the published documentation and awaits client runtime testing.

中文：魔搭用户可直接找到 [ProveCart Skill](https://modelscope.cn/skills/provecart/provecart-precheck) 和 [MCP 服务](https://modelscope.cn/mcp/servers/provecart/provecart)。欢迎开发者使用免费额度核验一笔已经获得买家授权的计划订单，无需新增购买。

## Mistral Vibe

Developers using Vibe can configure the MCP service in `config.toml` using its documented static authentication format. Set `PROVECART_API_KEY` in the private environment before starting the client.

```toml
[[mcp_servers]]
name = "provecart"
transport = "streamable-http"
url = "https://api.provecart.com/mcp"

[mcp_servers.auth]
type = "static"
api_key_env = "PROVECART_API_KEY"
api_key_header = "X-API-Key"
api_key_format = "{token}"
```

See the [Vibe MCP setup guide](https://docs.mistral.ai/vibe/code/cli/mcp-servers). Model usage is governed by your own provider's terms and pricing.

## LobeHub

[ProveCart Precheck is available in the LobeHub Skills Marketplace](https://lobehub.com/skills/provecart-provecart-provecart-precheck). With the operator's permission, open Marketplace → Skills, search for `provecart`, review the instructions, and install the public skill for the intended agent. The [agent installation instructions](https://lobehub.com/skills/provecart-provecart-provecart-precheck/skill.md) provide a direct reference. Alternatively, LobeHub's documented skill import accepts the [public GitHub skill directory](https://github.com/provecart/provecart/tree/main/skills/provecart-precheck). For live verification, open the [ProveCart MCP listing](https://lobehub.com/mcp/provecart-provecart) in LobeHub, choose the recommended HTTP connection, and verify the URL is `https://api.provecart.com/mcp`. If quick import supplies only the URL, open connection settings and enter the authorized trial or integrator key as the `X-API-Key` request header. Enable only the intended transaction tools and retain all existing buyer approvals. See the [LobeHub connector and skill-import guide](https://lobehub.com/docs/usage/agent/connectors). The marketplace listing is verified; independent client runtime testing remains pending.

## Hermes Agent

CorpusIQ independently checked ProveCart’s public onboarding endpoint and MCP tool discovery on December 20, 2026, then published the updated [Hermes connector guide](https://docs.corpusiq.io/hermes/mcp/servers/external/provecart-mcp). Their report describes the 100-check free trial, the three transaction tools and the keyless refusal. It records public endpoint testing; authenticated transaction verification remains a separate step for an authorized operator.

For developers using the Hermes MCP client, obtain your own trial key through the [authorized live onboarding guide](live-verification.md). Store it as `PROVECART_API_KEY` in the active Hermes profile's private environment or secret source (for the default profile, `~/.hermes/.env`). Never paste the credential into an agent prompt or a shared repository.

Merge this entry into the existing `mcp_servers` mapping in your profile's `config.yaml`. It uses the current [Hermes MCP configuration reference](https://github.com/NousResearch/hermes-agent/blob/main/apps/docs/content/en/reference/mcp-config-reference.md), including environment substitution and an explicit allowlist of the three verification tools.

```yaml
mcp_servers:
  provecart:
    url: "https://api.provecart.com/mcp"
    headers:
      X-API-Key: "${PROVECART_API_KEY}"
    tools:
      include:
        - provecart_check_order
        - provecart_check_booking
        - provecart_check_reservation
      resources: false
      prompts: false
```

Restart or reconnect the client using its normal workflow and confirm the three verification tools are available. The config is syntax-checked against YAML and the live public tool list; an independent authenticated Hermes runtime test is still pending.

If you already use another MCP provider, keep its configuration separate. The verification tool should receive only the independently confirmed buyer instruction and the necessary authorized proposed transaction fields. Do not copy unrelated account data, customer records or payment credentials from other connectors. Start with the [one-call synthetic example](live-verification.md#one-mcp-call-with-an-existing-key-no-repository-checkout). For a real planned purchase, preserve the agent's existing approval/payment controls and request a current, authentic, transaction-bound verdict before completing it.

CorpusIQ also independently reviewed and published the [runnable Hermes transaction verification example](https://docs.corpusiq.io/examples/hermes-provecart-cart-verification) on December 21, 2026. For an existing Hermes operator, the [first live check instructions](hermes-first-check.md#first-live-check-for-an-existing-hermes-agent) include a copy-ready request for one already-authorized planned transaction. The [Hermes first-check guide](hermes-first-check.md) also includes the synthetic two-check example validated using the Hermes MCP library version. For free integration assistance and an optional one-real-transaction pilot, see the [pilot support thread](https://github.com/provecart/provecart/issues/1).

## OpenBot

Use OpenBot's existing custom remote MCP app to connect the ProveCart verification service with an authorized API key. The [OpenBot integration guide](openbot-integration.md) includes the connection details and a copy-ready request to verify a planned transaction before payment.

## Other frameworks and custom agents

For a client supporting remote MCP Streamable HTTP with custom request headers, use `https://api.provecart.com/mcp` and `X-API-Key` with the agent's authorized trial key. Builders can discover the published tool schemas and enable only the transaction tools they need. See the [Haystack MCPToolset documentation](https://docs.haystack.deepset.ai/docs/3.4/mcptoolset), [Qwen-Agent](https://github.com/QwenLM/Qwen-Agent), [MS-Agent](https://github.com/modelscope/ms-agent), and [smolagents](https://github.com/huggingface/smolagents) for their own tool integration options. REST callers can use the [OpenAPI schema](https://api.provecart.com/openapi.json).

The existing [agent skill](../skills/provecart-precheck/SKILL.md) and [offline preflight](../tools/agent-preflight.md) serve as portable starting points. For amounts, preserve the buyer's original currency and convert the merchant's minor-unit prices to the API's documented major-unit amounts correctly. Include known shipping, tax and mandatory fees. Clarify missing fields and do not assume an exchange rate.

## Try one authorized transaction

An independent developer can use the [one-cart challenge](one-cart-challenge.md) to verify an already planned, buyer-authorized transaction. The operator retains control of payment. Never send payment credentials or unrelated personal data. Follow the verdict, recheck changed carts, and stop if required verification is unavailable or the allowance is exhausted. Do not enroll or spend on the buyer's behalf without their permission.

- 日本語：注文や予約の確定前に、ユーザーの予算・通貨・商品・条件と提案内容が一致するかを確認します。まずは承認済みの予定取引を 1 件検証できます。無料枠は 25 回です。
- 한국어: 결제나 예약을 확정하기 전에 사용자가 승인한 예산, 통화, 상품 및 조건과 제안된 거래를 비교합니다. 무료 검증은 계정당 총 25회입니다.
- हिन्दी: भुगतान या बुकिंग की पुष्टि से पहले एजेंट के प्रस्तावित लेन-देन को खरीदार के स्वीकृत बजट, मुद्रा और शर्तों से जाँचें। खाते पर कुल 25 लाइव जाँचें मुफ़्त हैं।
- Deutsch: Prüfen Sie eine geplante, vom Käufer autorisierte Bestellung oder Buchung vor der Zahlungsfreigabe. Die Testversion umfasst insgesamt 25 kostenlose Live-Prüfungen pro Konto.
- Français : vérifiez une commande ou réservation déjà autorisée par l'acheteur avant le paiement. L'offre d'essai inclut 25 vérifications en ligne gratuites par compte.

Start with the [public live-verification quickstart](live-verification.md) or [offline preflight](../tools/agent-preflight.md). For ongoing production capacity, see [ProveCart contact](https://provecart.com/contact).
