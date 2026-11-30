// Episodes 9-10: Azure API Management (Basic v2) in front of the course's Azure Functions MCP server.
// Deploys INTO the existing, dedicated course resource group. Creates no resource group, no subscription-level object and
// no Microsoft Entra object (the API and agent app registrations are created separately and passed in as ids).
//
// What it builds:
//   - a user-assigned identity for the gateway (its client id is what the backend admits) + Monitoring Metrics Publisher
//     on the existing Application Insights (Entra-authenticated telemetry; local auth stays disabled);
//   - REST API "diagnostics-api" imported from OpenAPI -> MCP server "diagnostics-mcp" GENERATED from two operations
//     (REST-to-MCP: tools only), protected by a subscription key and a small rate limit;
//   - MCP server "devops-mcp" = PASSTHROUGH to the existing Functions MCP endpoint (governing an existing MCP server),
//     protected by Microsoft Entra token validation;
//   - HTTP API "approvals-api" for the human approval step (not MCP).
// MCP server resources need API version 2025-09-01-preview or later (see docs/azure-deployment/APIM.md).
targetScope = 'resourceGroup'

@minLength(4)
@maxLength(12)
param suffix string
param location string = resourceGroup().location
param tags object
@description('Host name of the course Function App, e.g. func-mcpcourseXXXX.azurewebsites.net')
param functionHost string
@description('Name of the existing Application Insights component (from the functions deployment)')
param appInsightsName string
@description('Application (client) id of the course API app registration (token audience api://<id>)')
param apiAppId string
@description('Application (client) id of the course agent app registration (allowed MCP client)')
param agentAppId string
@description('Required by API Management. Use a mailbox you control or a non-delivering address; it is not published.')
param publisherEmail string = 'apim-lab@example.com'

var name = 'mcpcourse${suffix}'
var monitoringMetricsPublisher = '3913510d-42f4-4e42-8a64-420c390055eb'

resource insights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

resource gatewayIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-apim-${name}'
  location: location
  tags: tags
}

resource apim 'Microsoft.ApiManagement/service@2024-05-01' = {
  name: 'apim-${name}'
  location: location
  tags: tags
  sku: { name: 'BasicV2', capacity: 1 }
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: { '${gatewayIdentity.id}': {} }
  }
  properties: {
    publisherEmail: publisherEmail
    publisherName: 'MCP Masterclass 2027 lab'
  }
}

resource telemetryRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(insights.id, gatewayIdentity.id, monitoringMetricsPublisher)
  scope: insights
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', monitoringMetricsPublisher)
    principalId: gatewayIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource logger 'Microsoft.ApiManagement/service/loggers@2024-05-01' = {
  parent: apim
  name: 'appinsights'
  properties: {
    loggerType: 'applicationInsights'
    resourceId: insights.id
    credentials: {
      connectionString: insights.properties.ConnectionString
      identityClientId: gatewayIdentity.properties.clientId
    }
  }
  dependsOn: [ telemetryRole ]
}

resource diagnostics 'Microsoft.ApiManagement/service/diagnostics@2024-05-01' = {
  parent: apim
  name: 'applicationinsights'
  properties: {
    loggerId: logger.id
    alwaysLog: 'allErrors'
    sampling: { samplingType: 'fixed', percentage: 100 }
    verbosity: 'information'
    logClientIp: false               // no client IP addresses in the lab telemetry
    httpCorrelationProtocol: 'W3C'
  }
}

// Named values hold ids only (not secrets); policies reference them as {{name}}.
resource nvTenant 'Microsoft.ApiManagement/service/namedValues@2024-05-01' = {
  parent: apim
  name: 'course-tenant-id'
  properties: { displayName: 'course-tenant-id', value: subscription().tenantId, secret: false }
}

resource nvApi 'Microsoft.ApiManagement/service/namedValues@2024-05-01' = {
  parent: apim
  name: 'course-api-app-id'
  properties: { displayName: 'course-api-app-id', value: apiAppId, secret: false }
}

resource nvAgent 'Microsoft.ApiManagement/service/namedValues@2024-05-01' = {
  parent: apim
  name: 'course-agent-app-id'
  properties: { displayName: 'course-agent-app-id', value: agentAppId, secret: false }
}

resource nvGateway 'Microsoft.ApiManagement/service/namedValues@2024-05-01' = {
  parent: apim
  name: 'course-gateway-client-id'
  properties: { displayName: 'course-gateway-client-id', value: gatewayIdentity.properties.clientId, secret: false }
}

// ---------- Episode 9a: REST API -> generated MCP server (tools only) ----------
resource product 'Microsoft.ApiManagement/service/products@2024-05-01' = {
  parent: apim
  name: 'mcp-lab'
  properties: {
    displayName: 'MCP lab'
    subscriptionRequired: true
    approvalRequired: false
    subscriptionsLimit: 1
    state: 'published'
  }
}

resource labSubscription 'Microsoft.ApiManagement/service/subscriptions@2024-05-01' = {
  parent: apim
  name: 'mcp-lab-client'
  properties: {
    displayName: 'MCP lab client'
    scope: product.id
    state: 'active'
  }
}

resource diagApi 'Microsoft.ApiManagement/service/apis@2024-05-01' = {
  parent: apim
  name: 'diagnostics-api'
  properties: {
    displayName: 'Contoso diagnostics (REST)'
    path: 'diag'
    protocols: [ 'https' ]
    serviceUrl: 'https://${functionHost}/api/diag'
    subscriptionRequired: true
    format: 'openapi+json'
    value: loadTextContent('openapi-diagnostics.json')
  }
  dependsOn: [ nvTenant, nvApi, nvAgent, nvGateway ]
}

resource diagApiPolicy 'Microsoft.ApiManagement/service/apis/policies@2024-05-01' = {
  parent: diagApi
  name: 'policy'
  properties: { format: 'rawxml', value: loadTextContent('policies/diagnostics-api.xml') }
}

resource diagApiProduct 'Microsoft.ApiManagement/service/products/apis@2024-05-01' = {
  parent: product
  name: diagApi.name
}

resource diagMcp 'Microsoft.ApiManagement/service/apis@2025-09-01-preview' = {
  parent: apim
  name: 'diagnostics-mcp'
  properties: {
    type: 'mcp'
    displayName: 'Contoso diagnostics (MCP, generated from REST)'
    description: 'MCP tools generated by API Management from two operations of diagnostics-api'
    path: 'diagnostics-mcp'
    protocols: [ 'https' ]
    subscriptionRequired: true
  }
  dependsOn: [ diagApi ]
}

resource toolHealth 'Microsoft.ApiManagement/service/apis/tools@2025-09-01-preview' = {
  parent: diagMcp
  name: 'get-health'
  properties: {
    displayName: 'get-health'
    description: 'Current health checks for one fictional Contoso service (synthetic data)'
    operationId: '/apis/${diagApi.name}/operations/get-health'
  }
}

resource toolErrors 'Microsoft.ApiManagement/service/apis/tools@2025-09-01-preview' = {
  parent: diagMcp
  name: 'get-errors'
  properties: {
    displayName: 'get-errors'
    description: 'Top error codes for one fictional Contoso service in a look-back window (synthetic data)'
    operationId: '/apis/${diagApi.name}/operations/get-errors'
  }
}

resource diagMcpPolicy 'Microsoft.ApiManagement/service/apis/policies@2025-09-01-preview' = {
  parent: diagMcp
  name: 'policy'
  properties: { format: 'rawxml', value: loadTextContent('policies/diagnostics-mcp.xml') }
}

resource diagMcpProduct 'Microsoft.ApiManagement/service/products/apis@2024-05-01' = {
  parent: product
  name: diagMcp.name
}

// ---------- Episode 9b / 10: govern the EXISTING MCP server (passthrough) ----------
resource devopsMcp 'Microsoft.ApiManagement/service/apis@2025-09-01-preview' = {
  parent: apim
  name: 'devops-mcp'
  properties: {
    type: 'mcp'
    displayName: 'Contoso DevOps MCP (governed passthrough)'
    description: 'Passthrough to the Azure Functions MCP server; Entra token validation, rate limit, gateway identity'
    path: 'devops-mcp'
    protocols: [ 'https' ]
    serviceUrl: 'https://${functionHost}'
    subscriptionRequired: false
    mcpProperties: {
      transportType: 'streamable'   // dropped by the service in the course run (not echoed back)
      endpoints: { message: { uriTemplate: '/runtime/webhooks/mcp' } }   // the service requires a dictionary; the docs show an array
    }
  }
  dependsOn: [ nvTenant, nvApi, nvAgent, nvGateway ]
}

resource devopsMcpPolicy 'Microsoft.ApiManagement/service/apis/policies@2025-09-01-preview' = {
  parent: devopsMcp
  name: 'policy'
  properties: { format: 'rawxml', value: loadTextContent('policies/devops-mcp.xml') }
}

// ---------- Episode 9b / 10 (what the course run used): the SAME governance on a plain HTTP API ----------
// In the course run (2026-11-30, API version 2025-09-01-preview) the native passthrough above was accepted but the gateway
// answered MCP itself (serverInfo "Azure API Management", empty tools/list) and never called the backend. Streamable HTTP
// is ordinary HTTP POST/GET/DELETE on one URL, so an HTTP API in front of the Functions MCP endpoint, with the same policy,
// governs the existing server: Entra token validation, per-user rate limit, identity header overwrite, managed identity.
resource devopsMcpHttp 'Microsoft.ApiManagement/service/apis@2024-05-01' = {
  parent: apim
  name: 'devops-mcp-http'
  properties: {
    displayName: 'Contoso DevOps MCP (governed, HTTP proxy)'
    description: 'Streamable HTTP proxy to the Azure Functions MCP endpoint; same policy as devops-mcp'
    path: 'devops-mcp-http'
    protocols: [ 'https' ]
    serviceUrl: 'https://${functionHost}/runtime/webhooks'
    subscriptionRequired: false
  }
  dependsOn: [ nvTenant, nvApi, nvAgent, nvGateway ]
}

resource devopsMcpHttpOps 'Microsoft.ApiManagement/service/apis/operations@2024-05-01' = [for verb in [ 'POST', 'GET', 'DELETE' ]: {
  parent: devopsMcpHttp
  name: 'mcp-${toLower(verb)}'
  properties: {
    displayName: '${verb} /mcp'
    method: verb
    urlTemplate: '/mcp'
  }
}]

resource devopsMcpHttpPolicy 'Microsoft.ApiManagement/service/apis/policies@2024-05-01' = {
  parent: devopsMcpHttp
  name: 'policy'
  properties: { format: 'rawxml', value: loadTextContent('policies/devops-mcp.xml') }
}

// ---------- Episode 10: human approvals (HTTP, not MCP) ----------
resource approvalsApi 'Microsoft.ApiManagement/service/apis@2024-05-01' = {
  parent: apim
  name: 'approvals-api'
  properties: {
    displayName: 'Contoso approvals (human only)'
    path: 'approvals'
    protocols: [ 'https' ]
    serviceUrl: 'https://${functionHost}/api/approvals'
    subscriptionRequired: false
  }
  dependsOn: [ nvTenant, nvApi, nvAgent, nvGateway ]
}

resource approveOp 'Microsoft.ApiManagement/service/apis/operations@2024-05-01' = {
  parent: approvalsApi
  name: 'approve'
  properties: {
    displayName: 'Approve a pending request'
    method: 'POST'
    urlTemplate: '/{requestId}'
    templateParameters: [ { name: 'requestId', type: 'string', required: true } ]
  }
}

resource approvalsPolicy 'Microsoft.ApiManagement/service/apis/policies@2024-05-01' = {
  parent: approvalsApi
  name: 'policy'
  properties: { format: 'rawxml', value: loadTextContent('policies/approvals-api.xml') }
}

output apimName string = apim.name
output gatewayUrl string = apim.properties.gatewayUrl
output gatewayClientId string = gatewayIdentity.properties.clientId
output diagnosticsMcpUrl string = '${apim.properties.gatewayUrl}/diagnostics-mcp/mcp'
output devopsMcpUrl string = '${apim.properties.gatewayUrl}/devops-mcp/mcp'
output devopsMcpHttpUrl string = '${apim.properties.gatewayUrl}/devops-mcp-http/mcp'
output approvalsUrl string = '${apim.properties.gatewayUrl}/approvals'
output restDiagnosticsUrl string = '${apim.properties.gatewayUrl}/diag'
