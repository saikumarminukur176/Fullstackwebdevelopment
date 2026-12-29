using './main.bicep'

param location = 'uksouth'
param environment = 'test'
param workloadPrefix = 'pds'
param acrName = 'pdsmockacrtest001'
param aksNodeCount = 2
param aksNodeVmSize = 'Standard_D2s_v3'
