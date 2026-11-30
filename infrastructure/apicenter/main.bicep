// Episode 9: Azure API Center (Free plan) as the INVENTORY of the course's MCP server.
// API Center is a design-time catalog: it records what exists, where it runs and who owns it. It is NOT a runtime gateway:
// it does not proxy, authenticate, authorize or rate-limit calls (API Management does that).
// Deploys INTO the existing, dedicated course resource group.
targetScope = 'resourceGroup'

@minLength(4)
@maxLength(12)
param suffix string
param location string = resourceGroup().location
param tags object
@description('Resource id of the course API Management instance (the environment the MCP server runs in)')
param apimResourceId string
@description('Runtime URL of the governed MCP endpoint, e.g. https://apim-x.azure-api.net/devops-mcp/mcp')
param mcpRuntimeUrl string
@description('API kind for the MCP server entry. The portal registers MCP servers; "mcp" is tried first, see the episode README for the verified result.')
param apiKind string = 'mcp'

var name = 'mcpcourse${suffix}'

// New API centers start on the Free plan (verify in the portal: Settings > Pricing plan; the README records the check).
resource apic 'Microsoft.ApiCenter/services@2024-06-01-preview' = {
  name: 'apic-${name}'
  location: location
  tags: tags
  #disable-next-line BCP187   // not in the Bicep type definitions, but the service requires it on update
  sku: { name: 'Free' }
  properties: {}
}

resource ws 'Microsoft.ApiCenter/services/workspaces@2024-06-01-preview' = {
  parent: apic
  name: 'default'
  properties: { title: 'Default workspace', description: 'Course lab workspace' }
}

resource env 'Microsoft.ApiCenter/services/workspaces/environments@2024-06-01-preview' = {
  parent: ws
  name: 'apim-lab'
  properties: {
    title: 'API Management (course lab)'
    kind: 'development'
    description: 'The course lab API Management instance (Basic v2)'
    server: {
      type: 'Azure API Management'
      managementPortalUri: [ '${environment().portal}/#resource${apimResourceId}' ]
    }
  }
}

resource api 'Microsoft.ApiCenter/services/workspaces/apis@2024-06-01-preview' = {
  parent: ws
  name: 'contoso-devops-mcp'
  properties: {
    title: 'Contoso DevOps MCP server'
    kind: apiKind
    summary: 'Course lab MCP server: synthetic diagnostics, docs search and approval-gated sandbox work items'
    description: 'Remote MCP server (streamable HTTP) hosted on Azure Functions and governed by Azure API Management. Fictional Contoso data. Educational lab, deleted after recording.'
    contacts: [ { name: 'MCP Masterclass 2027 (course lab)', url: 'https://github.com/joyjeet/MCP-Masterclass-2027' } ]
    externalDocumentation: [ { title: 'Course repository', url: 'https://github.com/joyjeet/MCP-Masterclass-2027' } ]
    license: { name: 'MIT', url: 'https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/LICENSE' }
  }
}

resource version 'Microsoft.ApiCenter/services/workspaces/apis/versions@2024-06-01-preview' = {
  parent: api
  name: 'v1'
  properties: { title: 'v1', lifecycleStage: 'development' }
}

resource deployment 'Microsoft.ApiCenter/services/workspaces/apis/deployments@2024-06-01-preview' = {
  parent: api
  name: 'apim-lab'
  properties: {
    title: 'API Management lab endpoint'
    description: 'Governed MCP endpoint (Entra token required)'
    environmentId: '/workspaces/${ws.name}/environments/${env.name}'
    versionId: '/workspaces/${ws.name}/apis/${api.name}/versions/${version.name}'   // exactly one of versionId / definitionId is required
    server: { runtimeUri: [ mcpRuntimeUrl ] }
    state: 'active'
  }
}

output apiCenterName string = apic.name
output apiId string = api.id
