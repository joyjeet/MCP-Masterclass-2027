// Episode 10: one table in the Episode 6 storage account (shared keys stay disabled) and a data-plane role for the learner
// on THAT storage account only. Resource-group scope; creates no group, no subscription object and no Entra object.
targetScope = 'resourceGroup'

@description('Name of the existing course storage account (Episode 6 output storageAccountName)')
param storageAccountName string
param learnerPrincipalId string
@allowed([ 'User', 'ServicePrincipal' ])
param learnerPrincipalType string = 'User'
param tableName string = 'workitems'

var tableDataContributor = '0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3'   // Storage Table Data Contributor (built-in)

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: storageAccountName
}

resource tableService 'Microsoft.Storage/storageAccounts/tableServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource table 'Microsoft.Storage/storageAccounts/tableServices/tables@2023-05-01' = {
  parent: tableService
  name: tableName
}

resource learnerRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, learnerPrincipalId, tableDataContributor)
  scope: storage
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', tableDataContributor)
    principalId: learnerPrincipalId
    principalType: learnerPrincipalType
  }
}

output tableEndpoint string = storage.properties.primaryEndpoints.table
output tableName string = table.name
