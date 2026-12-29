#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Deploys the PDS Mock GitOps Azure infrastructure using Bicep and Azure CLI.
.PARAMETER Environment
    Target environment: dev or test.
.PARAMETER ResourceGroup
    Target Azure resource group name.
.PARAMETER Location
    Azure region (default: uksouth).
.PARAMETER WhatIf
    Run a what-if preview without applying changes.
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('dev', 'test')]
    [string]$Environment,

    [Parameter(Mandatory = $true)]
    [string]$ResourceGroup,

    [string]$Location = 'uksouth',
    [switch]$WhatIf
)

$ErrorActionPreference = 'Stop'

$infraDir = Split-Path -Parent $PSScriptRoot
$templateFile = Join-Path $infraDir 'main.bicep'
$paramFile = Join-Path $infraDir "parameters.$Environment.bicepparam"

Write-Host "Ensuring resource group '$ResourceGroup' exists in '$Location'..." -ForegroundColor Cyan
az group create --name $ResourceGroup --location $Location --output none

if ($WhatIf) {
    Write-Host "Running Bicep what-if for environment '$Environment'..." -ForegroundColor Yellow
    az deployment group what-if `
        --resource-group $ResourceGroup `
        --template-file $templateFile `
        --parameters $paramFile
    exit 0
}

Write-Host "Deploying Bicep template for environment '$Environment'..." -ForegroundColor Green
az deployment group create `
    --resource-group $ResourceGroup `
    --name "pds-mock-$Environment" `
    --template-file $templateFile `
    --parameters $paramFile

if ($LASTEXITCODE -ne 0) {
    throw "Bicep deployment failed with exit code $LASTEXITCODE."
}

Write-Host "Deployment complete. Next step: install ArgoCD on AKS and apply gitops/argocd/*.yaml." -ForegroundColor Cyan
