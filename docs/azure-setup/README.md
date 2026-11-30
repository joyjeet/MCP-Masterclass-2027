# Azure setup for Part 2 (Episodes 6–10)

> Part 1 (Episodes 1–5) needs **no Azure account**. Read this only when you start Part 2.
> Offer details below were read from Microsoft's pages on **2026-11-30**. Offers change, so check the linked pages yourself.
> This guide never asks you to share card, phone or identity details, and the course videos never show those screens.

## What it costs, honestly
- Some Part 2 services are **not free**: Azure API Management and model inference in Microsoft Foundry are billed, and others may be.
  The course's own run is budgeted below USD 15. See [`../azure-deployment/COST_ESTIMATE.md`](../azure-deployment/COST_ESTIMATE.md).
- **Budget alerts do not stop billing.** Microsoft's budgets tutorial: *"Resources aren't affected, and your consumption isn't stopped."*
  Cost data *"is typically available within 8-24 hours and budgets are evaluated against these costs every 24 hours."*
- The only reliable way to stop charges is to **delete the resource group** when you finish (step 19).

## 1. Visit the official sign-up page
https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account/

## 2. Sign in with a Microsoft account or a GitHub account
The free-account terms say you need *"a phone number, a credit card or a debit card (non-prepaid), and a Microsoft account or a GitHub account."*

## 3. Check eligibility for a free account
- *"Available only to new Azure customers"*, and *"limited to one Azure free account per eligible customer."*
- Only in listed countries/regions (see the terms: https://azure.microsoft.com/en-us/pricing/offers/ms-azr-0044p/).
- **Not everyone qualifies.** If you do not, use pay-as-you-go (step 6) and keep the cleanup discipline below.

## 4. Understand the promotional credit (if eligible)
As of 2026-11-30 the page offers a *"$200 credit"* to be used *"within the first 30 days of sign-up"* (billed in your local currency
per the terms), plus *"12 months of select free services"* for new customers and some *"always free"* services.
Unused credit does not carry over.

## 5. Identity verification
Microsoft asks for a phone number and a card. The terms say the card is *"initially NOT be charged, except for a temporary
authorization hold"* (the page mentions a temporary $1 authorization that is reversed). Never paste these details anywhere
else, and never record these screens.

## 6. Free account vs pay-as-you-go
*"Within 30 days of sign-up or upon exhaustion of the credits (whichever occurs first), you must upgrade to a pay-as-you-go
subscription by removing the spending limit"* to keep using the account. Upgrading means you pay for what you use.
Free accounts can also have service and quota restrictions, and some services (for example certain API Management tiers or
Foundry models) may need a paid subscription.

## 7. Choose a learning subscription
Use a subscription that is **yours and meant for learning**. Never use an employer, customer or production subscription.
Visual Studio subscriptions with monthly credit also work. Their billing period may not align to the calendar month.

## 8. Sign in to the Azure portal
https://portal.azure.com

## 9. Install the Azure CLI
| Platform | Command |
|---|---|
| macOS | `brew install azure-cli` |
| Linux | https://learn.microsoft.com/cli/azure/install-azure-cli-linux |
| Windows | `winget install Microsoft.AzureCLI` |

## 10. Install the Azure Developer CLI (azd)
| Platform | Command |
|---|---|
| macOS | `brew install azure/azd/azd` |
| Linux | `curl -fsSL https://aka.ms/install-azd.sh \| bash` |
| Windows | `winget install microsoft.azd` |
Versions used by the course are in [`VERSIONS.md`](../../VERSIONS.md).

## 11. Sign in
```bash
az login
azd auth login
```

## 12. List your subscriptions
```bash
az account list --query "[].{name:name, id:id, state:state, isDefault:isDefault}" -o table
```

## 13. Select the learning subscription explicitly
```bash
az account set --subscription "<your-learning-subscription-id>"
```
The course scripts also pass `--subscription` on every command and never rely on the CLI default alone.

## 14. Verify the current subscription
```bash
az account show --query "{name:name, id:id, tenant:tenantId, user:user.name}" -o table
```

## 15. Check your permissions
You need **Owner** or **Contributor** on the subscription (or at least on the resource group you create) to deploy, and
**Owner** or **User Access Administrator** to create role assignments (Episodes 7–10 use managed identity role assignments).
```bash
az role assignment list --assignee "$(az ad signed-in-user show --query id -o tsv)" --all \
  --query "[].{role:roleDefinitionName, scope:scope}" -o table
```

## 16. Create a dedicated learning resource group
Everything in Part 2 goes into **one** new group, so cleanup is one command.
```bash
RUN=$(date +%Y%m%d%H%M)
RG="rg-mcp-masterclass-2027-lab-$RUN"
az group create --subscription "<sub-id>" --name "$RG" --location eastus \
  --tags Project=MCP-Masterclass-2027 Purpose=TemporaryEducationalLab CleanupRequired=true
```
PowerShell: `$RUN = Get-Date -Format yyyyMMddHHmm; $RG = "rg-mcp-masterclass-2027-lab-$RUN"`.

## 17. Configure a resource-group budget
Portal: **Cost Management + Billing → Subscriptions → (your subscription) → Resource groups → (your group) → Budgets → Add**.
Set an amount (the course uses USD 25 as a ceiling and plans to spend below USD 15) and alerts at 50/75/90/100 %.
You need Contributor permission. CLI (Microsoft recommends the REST API because the CLI may lag):
```bash
az consumption budget create-with-rg --resource-group "$RG" --budget-name mcp-course-budget \
  --amount 25 --category Cost --time-grain Monthly --start-date 2026-12-01 --end-date 2027-03-01
```
Remember: a budget **notifies** you. It does not stop anything.

## 18. Review cost estimates before every deployment
Use the pricing calculator (https://azure.microsoft.com/en-us/pricing/calculator/) and the course's estimate
([`COST_ESTIMATE.md`](../azure-deployment/COST_ESTIMATE.md)). API Management bills per hour from creation: provision it last and delete it first.

## 19. Clean up everything
```bash
az group delete --subscription "<sub-id>" --name "$RG" --yes
az group exists --subscription "<sub-id>" --name "$RG"     # repeat until it prints false
```
Then check for soft-deleted items you created (Key Vault, Cognitive Services / Foundry):
```bash
az keyvault list-deleted --subscription "<sub-id>" -o table
az cognitiveservices account list-deleted --subscription "<sub-id>" -o table
```
Purge **only** items you created for this course. If you created a Microsoft Entra app registration in Episode 7, delete
it too (`az ad app delete --id <your-app-id>`). App registrations are not inside the resource group.

## Official links
- Azure account: https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account/
- Free account terms: https://azure.microsoft.com/en-us/pricing/offers/ms-azr-0044p/
- Budgets tutorial: https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets
- Pricing calculator: https://azure.microsoft.com/en-us/pricing/calculator/
