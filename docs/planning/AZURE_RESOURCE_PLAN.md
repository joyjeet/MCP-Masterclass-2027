# Azure resource plan and inventory

Status: **PLANNED — nothing created.** Every creation and deletion needs owner authorization (prompt §2, §13). Use a
personal or learning subscription only, never employer or customer tenants.

| # | Resource | Created by | Episode | Tier / plan | Lifetime | Cleanup |
|---|---|---|---|---|---|---|
| 1 | Resource group `rg-mcpcourse-<suffix>` | azd | 6 | — | recording window | `azd down` (verify empty) |
| 2 | Function app | azd template | 6 | Flex Consumption, on-demand only | window | azd down |
| 3 | Storage account (Functions + Table work items) | azd template | 6, 10 | Standard LRS (template default — verify) | window | azd down |
| 4 | Application Insights + Log Analytics | azd template | 6, 10 | pay-as-you-go | window | azd down |
| 5 | User-assigned managed identity (if the template creates one) | azd template | 6 | — | window | azd down |
| 6 | Entra app registration (API, app roles) | owner / CLI | 7 | — | until course end | owner deletes (tenant object, not in RG) |
| 7 | Foundry resource + project + model deployment | owner / portal | 8 | model TBD | window | portal delete + purge check |
| 8 | API Management instance | CLI / portal | 9 | **Developer** | ≤ 48 h | delete + **purge soft-deleted APIM** |
| 9 | API Center | CLI / portal | 9 | Free | window | delete |

Inventory file (created at Ep6): `infrastructure/RESOURCE_INVENTORY.json`, holding resource ids with sanitised
subscription and tenant ids, creation time, creator command and deletion verification. A resource is cleaned up only if it
is in this inventory **and** covered by the owner's authorization. Shared or unrelated resources are never deleted.

Prerequisites to confirm with the owner before Ep6:
- subscription and region (Flex Consumption regions only; Foundry model availability in the same region);
- rights to create Entra app registrations;
- the budget alert.
