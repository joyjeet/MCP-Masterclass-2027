# Part 2 cost estimate (planning figure, not a quote)

Prices are USD, East US, pay-as-you-go, read from the official pricing pages on **2026-11-30**. Prices change; recheck
before you deploy. **Budget alerts do not stop billing**, and only deleting the resource group stops charges.

Course rule for the maintainer's own run: plan below **USD 15**, stop optional provisioning near 15, start early cleanup
near 20, never start anything that could reasonably take the total above 25.

| Service (Episodes) | Configuration | Price on the page | Lab usage assumption | Planned cost |
|---|---|---|---|---|
| Azure Functions, Flex Consumption (6–10) | on-demand only, no Always Ready, no VNet | $0.000026/GB-s, $0.40 per million executions; monthly free grant of 100,000 GB-s and 250,000 executions *"on paid, consumption subscriptions only"* | a few thousand short calls | **< $0.10** (could be $0 if the free grant applies to your subscription) |
| Storage account (6–10) | Standard LRS; Table storage for work items | not priced in this estimate; *"not included in the free grant"* | MBs of data, thousands of transactions | **cents** (unverified, check the storage pricing page) |
| Log Analytics / Application Insights (6–10) | pay-as-you-go ingestion, minimal sampling | not priced in this estimate | well under 1 GB | **cents** (unverified) |
| Microsoft Foundry model (8, 10) | smallest listed chat model, e.g. GPT-5-nano Global | $0.05 input / $0.40 output per 1M tokens | ≤ 1M input + 200K output tokens | **≈ $0.13** |
| Azure API Management (9, 10) | **Developer** (cheapest tier that supports MCP; Consumption does not) | $0.0658 per hour, billed while it exists | created on the recording day, deleted the same day: ≤ 12 h | **≈ $0.79** (24 h ≈ $1.58) |
| Azure API Center (9) | Free plan | $0.00 (200 APIs; the pricing page shows a 90-day limit, the Learn overview says none) | 1 service, a few APIs | **$0** |
| Microsoft Entra ID app registration (7) | one app registration for the course | no charge for app registrations | — | **$0** |
| **Total planned** | | | | **≈ $1–5** (ceiling 25) |

Why the plan is far below the ceiling: the only service that bills by the hour is API Management, and it exists only
during its own recording session. Everything else is consumption-billed.

Biggest risks, and the control for each:
- **API Management left running.** It costs about $1.58/day on Developer, about $4.93/day on Basic v2, and about $23/day on Standard v2 (never used here).
  Provision it last and delete it first. The lab's lifecycle tool records its creation and the cleanup check fails while it exists.
- **Forgotten resource group.** The group carries `ExpiryUtc` and `CleanupRequired=true` tags. The cleanup step is mandatory and verified (`az group exists` = false).
- **Model loops.** Use the smallest model, and set a low max output token count.
- **Soft-deleted resources.** Foundry/Cognitive Services and Key Vault can be soft-deleted after their group is deleted. List
  and purge only what you created.

## The course's own runs (2026-11-30)
| Run | Episodes | Lifetime | Hourly-billed service | Recorded cost |
|---|---|---|---|---|
| 1 | 6, 7, 8, 10 | about 4 h | none (no API Management) | conservative estimate **≤ $2.00**; Cost Management had no rows yet at cleanup |
| 2 | 9, 10 capstone | 17:45–19:10 UTC (about 1.4 h) | API Management **Basic v2** (about $0.21/h; activation alone took 42 min) | conservative estimate **≤ $1.00** (≈ $0.28 API Management + cents) |

Basic v2 was used instead of Developer because v2 tiers usually provision faster; in this run activation still took 42
minutes, so budget for that wait. Actual amounts from Cost Management will replace the estimates once they appear
(data lags 8–24 hours). Both runs were deleted and verified: group gone, soft-deleted API Management and Foundry
resources purged, course app registrations deleted and purged.
