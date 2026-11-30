// Episode 6: Azure Functions (Flex Consumption) hosting the DevOps MCP tools with the Functions MCP extension.
// Deploys INTO an existing, dedicated course resource group (targetScope = resourceGroup). It creates no resource group,
// no subscription-level object and no Microsoft Entra object. Episode 7: pass authClientId (an app registration created
// separately, never from this template) to put App Service Authentication in front of the MCP endpoint.
// Property names follow Azure-Samples/remote-mcp-functions-python @ d6d67a38ac9d (MIT), simplified: no VNet, no AVM modules.
targetScope = 'resourceGroup'

@description('Short unique suffix, lowercase letters/digits (e.g. the course run id)')
@minLength(4)
@maxLength(12)
param suffix string
param location string = resourceGroup().location
@description('Tags applied to every resource (the course ownership tags)')
param tags object
@description('Flex Consumption instance memory (MB)')
@allowed([512, 2048, 4096])
param instanceMemoryMB int = 2048
@description('Upper bound on scale-out: keeps a runaway client from creating many instances')
@minValue(1)
@maxValue(100)
param maximumInstanceCount int = 10
@description('Daily Log Analytics ingestion cap in GB: a hard cost control for the lab')
param logDailyQuotaGb string = '0.1'

@description('Episode 7: application (client) id of the course API app registration. Empty = Episode 6 (function key only).')
param authClientId string = ''
@description('Episode 7: client applications allowed to call the API (azp/appid). Defaults: Azure CLI, Visual Studio Code.')
param allowedClientApps array = [
  '04b07795-8ddb-461a-bbee-02f9e1bf7b46'
  'aebc6443-996d-45c2-90f0-388ff96faa56'
]
@description('Episode 7: delegated scope advertised in protected resource metadata (preview feature)')
param authScope string = 'user_impersonation'

@description('Episode 10 capstone: client id of the API Management gateway identity. When set, App Service Authentication admits ONLY that client (direct calls are refused) and the app reads the end user from the gateway assertion.')
param gatewayClientId string = ''

var name = 'mcpcourse${suffix}'
var deploymentContainer = 'app-package'
// Built-in role definition ids (https://learn.microsoft.com/azure/role-based-access-control/built-in-roles)
var storageBlobDataOwner = 'b7e6dc6d-f1e8-4753-8033-0f276bb0955b'
var storageTableDataContributor = '0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3'
var monitoringMetricsPublisher = '3913510d-42f4-4e42-8a64-420c390055eb'
var entraAuth = !empty(authClientId)
var gatewayMode = entraAuth && !empty(gatewayClientId)
var tenantId = subscription().tenantId
var authAppSettings = entraAuth ? {
  // identity now comes from Entra tokens validated by the platform, so the system key is no longer the gate.
  // This override exists ONLY together with authsettingsV2 below (never an anonymous endpoint without authentication).
  AzureFunctionsJobHost__extensions__mcp__system__webhookAuthorizationLevel: 'Anonymous'
  WEBSITE_AUTH_PRM_DEFAULT_WITH_SCOPES: 'api://${authClientId}/${authScope}'
  WEBSITE_AUTH_AAD_ALLOWED_TENANTS: tenantId
  COURSE_ALLOWED_TENANT: tenantId          // second, in-app tenant check (defence in depth)
} : {}
var gatewaySettings = gatewayMode ? { COURSE_GATEWAY_CLIENT_ID: gatewayClientId } : {}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-${name}'
  location: location
  tags: tags
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'st${name}'
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    allowSharedKeyAccess: false          // no account keys: identities only
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    publicNetworkAccess: 'Enabled'
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource container 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: deploymentContainer
}

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${name}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
    workspaceCapping: { dailyQuotaGb: json(logDailyQuotaGb) }
  }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-${name}'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logs.id
    DisableLocalAuth: true
  }
}

resource plan 'Microsoft.Web/serverfarms@2024-04-01' = {
  name: 'plan-${name}'
  location: location
  tags: tags
  kind: 'functionapp'
  sku: { tier: 'FlexConsumption', name: 'FC1' }
  properties: { reserved: true }
}

resource blobOwner 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, identity.id, storageBlobDataOwner)
  scope: storage
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageBlobDataOwner)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource tableContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, identity.id, storageTableDataContributor)
  scope: storage
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageTableDataContributor)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource metricsPublisher 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(insights.id, identity.id, monitoringMetricsPublisher)
  scope: insights
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', monitoringMetricsPublisher)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource app 'Microsoft.Web/sites@2024-04-01' = {
  name: 'func-${name}'
  location: location
  tags: tags
  kind: 'functionapp,linux'
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: { '${identity.id}': {} }
  }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    siteConfig: { minTlsVersion: '1.2', ftpsState: 'Disabled' }
    functionAppConfig: {
      deployment: {
        storage: {
          type: 'blobContainer'
          value: '${storage.properties.primaryEndpoints.blob}${deploymentContainer}'
          authentication: { type: 'UserAssignedIdentity', userAssignedIdentityResourceId: identity.id }
        }
      }
      scaleAndConcurrency: { instanceMemoryMB: instanceMemoryMB, maximumInstanceCount: maximumInstanceCount }
      runtime: { name: 'python', version: '3.13' }
    }
  }
  dependsOn: [ blobOwner ]
}

resource settings 'Microsoft.Web/sites/config@2024-04-01' = {
  parent: app
  name: 'appsettings'
  properties: union({
    AzureWebJobsStorage__credential: 'managedidentity'
    AzureWebJobsStorage__clientId: identity.properties.clientId
    AzureWebJobsStorage__blobServiceUri: storage.properties.primaryEndpoints.blob
    AzureWebJobsStorage__tableServiceUri: storage.properties.primaryEndpoints.table
    APPLICATIONINSIGHTS_CONNECTION_STRING: insights.properties.ConnectionString
    APPLICATIONINSIGHTS_AUTHENTICATION_STRING: 'ClientId=${identity.properties.clientId};Authorization=AAD'
    DEVOPS_SAMPLE_DATA: '/home/site/wwwroot/sample-data'
    DEVOPS_CONTRACTS_DIR: '/home/site/wwwroot/contracts'
    COURSE_TABLE_ENDPOINT: storage.properties.primaryEndpoints.table   // Episode 10: sandbox work items (managed identity)
    COURSE_TABLE_NAME: 'workitems'
    AZURE_CLIENT_ID: identity.properties.clientId
  }, authAppSettings, gatewaySettings)
}

resource auth 'Microsoft.Web/sites/config@2024-04-01' = if (entraAuth) {
  parent: app
  name: 'authsettingsV2'
  properties: {
    platform: { enabled: true, runtimeVersion: '~1' }
    globalValidation: {
      requireAuthentication: true
      unauthenticatedClientAction: 'Return401'
    }
    httpSettings: { requireHttps: true, forwardProxy: { convention: 'NoProxy' } }
    identityProviders: {
      azureActiveDirectory: {
        enabled: true
        registration: {
          openIdIssuer: '${environment().authentication.loginEndpoint}${tenantId}/v2.0'
          clientId: authClientId
        }
        validation: {
          allowedAudiences: [ 'api://${authClientId}', authClientId ]
          defaultAuthorizationPolicy: { allowedApplications: gatewayMode ? [ gatewayClientId ] : allowedClientApps }
        }
      }
    }
    login: { tokenStore: { enabled: false } }
  }
  dependsOn: [ settings ]
}

output functionAppName string = app.name
output functionAppHost string = app.properties.defaultHostName
output mcpEndpoint string = 'https://${app.properties.defaultHostName}/runtime/webhooks/mcp'
output storageAccountName string = storage.name
output identityClientId string = identity.properties.clientId
output entraAuthEnabled bool = entraAuth
output gatewayMode bool = gatewayMode
output appInsightsName string = insights.name
output logAnalyticsName string = logs.name
