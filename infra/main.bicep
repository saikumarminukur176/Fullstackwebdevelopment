targetScope = 'resourceGroup'

@description('Azure region for all resources')
param location string = resourceGroup().location

@description('Environment suffix (dev or test)')
@allowed([
  'dev'
  'test'
])
param environment string

@description('Short workload prefix')
param workloadPrefix string = 'pds'

@description('Globally unique ACR Premium name (alphanumeric only)')
param acrName string

@description('AKS node count')
param aksNodeCount int = 2

@description('AKS node VM size')
param aksNodeVmSize string = 'Standard_D2s_v3'

var tags = {
  workload: 'pds-mock-gitops'
  environment: environment
  managedBy: 'bicep'
}

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring-${environment}'
  params: {
    location: location
    workspaceName: '${workloadPrefix}-law-${environment}'
    tags: tags
  }
}

module acr 'modules/acr.bicep' = {
  name: 'acr-${environment}'
  params: {
    location: location
    acrName: acrName
    tags: tags
  }
}

module aks 'modules/aks.bicep' = {
  name: 'aks-${environment}'
  params: {
    location: location
    clusterName: '${workloadPrefix}-aks-${environment}'
    nodeCount: aksNodeCount
    nodeVmSize: aksNodeVmSize
    logAnalyticsWorkspaceId: monitoring.outputs.workspaceId
    acrName: acr.outputs.acrName
    tags: tags
  }
}

output acrLoginServer string = acr.outputs.loginServer
output aksClusterName string = aks.outputs.clusterName
output logAnalyticsWorkspaceId string = monitoring.outputs.workspaceId
