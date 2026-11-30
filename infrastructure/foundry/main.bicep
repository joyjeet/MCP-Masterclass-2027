// Episode 8: a Microsoft Foundry (AIServices) resource with one small GPT-5-nano deployment, in the EXISTING course
// resource group. Entra-only (local keys disabled). Creates no resource group, no subscription-level object, no Entra object.
targetScope = 'resourceGroup'

@minLength(4)
@maxLength(12)
param suffix string
param location string = resourceGroup().location
param tags object
@description('Object id of the person who runs the Episode 8 client (gets Cognitive Services OpenAI User on THIS resource only)')
param learnerPrincipalId string
@allowed([ 'User', 'ServicePrincipal' ])
param learnerPrincipalType string = 'User'
@description('Model deployment capacity in thousands of tokens per minute: small on purpose')
@minValue(1)
@maxValue(50)
param capacityK int = 10
param modelName string = 'gpt-5-nano'
param modelVersion string = '2025-08-07'

var name = 'ais-mcpcourse${suffix}'
var openAiUser = '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'   // Cognitive Services OpenAI User (built-in)

resource account 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: name
  location: location
  tags: tags
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    customSubDomainName: name
    disableLocalAuth: true                 // Entra tokens only, no API keys
    publicNetworkAccess: 'Enabled'
  }
}

resource deployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: account
  name: modelName
  sku: { name: 'GlobalStandard', capacity: capacityK }
  properties: {
    model: { format: 'OpenAI', name: modelName, version: modelVersion }
    versionUpgradeOption: 'NoAutoUpgrade'
  }
}

resource learnerRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(account.id, learnerPrincipalId, openAiUser)
  scope: account
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', openAiUser)
    principalId: learnerPrincipalId
    principalType: learnerPrincipalType
  }
}

output endpoint string = 'https://${name}.openai.azure.com/openai/v1/'
output deploymentName string = deployment.name
output accountName string = account.name
