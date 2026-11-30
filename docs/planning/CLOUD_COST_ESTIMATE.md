# Cloud cost estimate — Episodes 6–10

Prices: Azure Retail Prices API (`prices.azure.com`), retrieved 2026-11-29, region **eastus**, USD, pay-as-you-go list
prices. They exclude tax, discounts, credits and free-account offers. Free-credit eligibility is **not assumed**.
Nothing has been deployed and no money has been spent.

## Unit prices (actual API values)
| Service | Meter | Price |
|---|---|---|
| API Management **Developer** | unit-hour | **$0.0658 / h** (≈ $1.58/day, ≈ $48/month) |
| API Management Basic v2 | unit-hour | $0.20548 / h (+ $0.03 per 10K calls beyond included) |
| API Management Standard v2 | unit-hour | $0.9589 / h |
| API Management Consumption | per 10K calls | $0.035 (first tier $0) — **not in the MCP-supported tier list** |
| Functions **Flex Consumption** on-demand | execution time | $0 first tier, then $0.000026 / GB-s |
| Functions Flex Consumption on-demand | executions | $0 first tier, then $0.000004 per 10 executions |
| Functions Flex "Always Ready" | baseline | $0.000004 / GB-s — **not used** (avoid always-on cost) |
| Azure API Center **Free** | unit-hour | $0 |
| Azure API Center Standard | unit-hour | $0.9575 / h — not used |
| Storage account, Application Insights / Log Analytics | — | **not priced yet** (small volumes; price at Ep6) |
| Foundry model inference | per token | **not priced yet** — depends on the model and region chosen at Ep8 |

The size of the free monthly grant behind the "$0 first tier" meters is **not verified** here.

## Course workload (bounded)
- About 1,000 tool calls in total across rehearsals and recording, about 2 s each at 0.5 GB → about 1,000 GB-s. That is
  about $0.03 even with no free grant.
- APIM Developer kept alive only for Ep9–10 recording, planned at 48 hours: **about $3.16**. If it is accidentally left
  running for a week: about $11. For a month: about $48.
- API Center Free: $0.
- Foundry: about 50 agent runs at about 10K tokens each, so about 0.5M tokens. Cost = 0.5M × the chosen model's price,
  which is TBD before Ep8 authorization.

**Planning estimate excluding model tokens: about $3–6 for a 48-hour cloud window.** Recommended guard: an Azure budget
alert at **$25** on the dedicated resource group, set by the owner.

## Cost controls
Dedicated resource group; no always-ready instances; bounded load tests (≤ 20 calls for the rate-limit demo); APIM
created as late as possible and deleted after Ep10; `azd down` plus an inventory check; daily cost check during the
window. Provisioning time for APIM Developer is not verified here. The docs describe tier creation as potentially
lengthy, so it is planned as an editing cut.

## Local equivalents for learners without Azure
Episodes 1–5 are fully local. For Episodes 6–10, the repository provides local runs (Functions Core Tools + Azurite, a
local token-check stub for the authorisation logic, and an APIM-free gateway explanation). These are clearly labelled
**LOCAL SIMULATION — not Azure**, and are never presented as real cloud execution.
