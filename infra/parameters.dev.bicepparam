using './main.bicep'

param location = 'uksouth'
param environment = 'dev'
param workloadPrefix = 'pds'
param acrName = 'pdsmockacrdev001'
param aksNodeCount = 2
param aksNodeVmSize = 'Standard_D2ns_v6'
