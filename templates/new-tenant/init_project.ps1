# init_project.ps1 - Script de criação de novo Tenant (PowerShell)
param(
    [Parameter(Mandatory=$true)]
    [string]$TenantName,
    
    [Parameter(Mandatory=$false)]
    [string]$BaseDir = "C:\dev\tenants"
)

$ErrorActionPreference = "Stop"

Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "         SEAFEETSTARKEN - TENANT SCAFFOLDING        " -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Criando estrutura para: $TenantName..." -ForegroundColor Yellow

$tenantPath = Join-Path $BaseDir $TenantName
$corePath = Join-Path $tenantPath "core"
$skillsCustomPath = Join-Path $tenantPath "skills-custom"
$configPath = Join-Path $tenantPath "config"
$tenantConfigPath = Join-Path $configPath $TenantName

# 1. Cria a árvore de diretórios
Write-Host "[1/4] Criando pastas físicas..." -ForegroundColor White
New-Item -ItemType Directory -Path $corePath -Force | Out-Null
New-Item -ItemType Directory -Path $skillsCustomPath -Force | Out-Null
New-Item -ItemType Directory -Path $tenantConfigPath -Force | Out-Null

# 2. Copia os arquivos de template de configuração
Write-Host "[2/4] Copiando arquivos de configuração base..." -ForegroundColor White
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Definition
$srcConfig = Join-Path $scriptPath "config\tenant_name\config.json.example"
$srcEnv = Join-Path $scriptPath "config\tenant_name\.env.example"

$destConfig = Join-Path $tenantConfigPath "config.json"
$destEnv = Join-Path $tenantConfigPath ".env"

if (Test-Path $srcConfig) {
    Copy-Item $srcConfig $destConfig -Force
    # Personaliza o slug e nome no config.json gerado
    $configContent = Get-Content $destConfig -Raw
    $configContent = $configContent -replace '"Cliente Exemplo"', ('"' + $TenantName + '"')
    $configContent = $configContent -replace '"cliente_exemplo"', ('"' + $TenantName.ToLower().Replace(" ", "_") + '"')
    Set-Content $destConfig $configContent
}
if (Test-Path $srcEnv) {
    Copy-Item $srcEnv $destEnv -Force
}

# 3. Cria arquivos de placeholders
Write-Host "[3/4] Inicializando arquivos de documentação local..." -ForegroundColor White
$readmeContent = @"
# Tenant: $TenantName

Estrutura local de desenvolvimento criada via **SeafeetStarken Engine**.

## Pastas
- `core/`: Código-fonte da aplicação do cliente.
- `skills-custom/`: Instruções e regras específicas do cliente (Persona, Regras de Lead, Tom de voz).
- `config/$($TenantName.ToLower().Replace(" ", "_"))/`: Configurações de API e chaves de ambiente.
"@
Set-Content (Join-Path $tenantPath "README.md") $readmeContent

# 4. Gera o workspace integrado para o VS Code
Write-Host "[4/4] Gerando VS Code Workspace..." -ForegroundColor White
$workspacePath = Join-Path $tenantPath "$($TenantName.ToLower().Replace(" ", "-")).code-workspace"
$workspaceJson = @"
{
  "folders": [
    {
      "name": "Tenant - Core",
      "path": "core"
    },
    {
      "name": "Tenant - Custom Skills",
      "path": "skills-custom"
    },
    {
      "name": "Tenant - Config",
      "path": "config"
    },
    {
      "name": "Framework - NotFair (Dispatcher)",
      "path": "C:\\Users\\juanf\\OneDrive\\Documents\\Realizzati Moveis\\skills\\NotFair"
    },
    {
      "name": "Framework - Awesome Skills (Motor)",
      "path": "C:\\Users\\juanf\\OneDrive\Documents\\Realizzati Moveis\\skills\\antigravity-awesome-skills"
    }
  ],
  "settings": {
    "files.exclude": {
      "**/.git": true,
      "**/node_modules": false
    }
  }
}
"@
Set-Content $workspacePath $workspaceJson

Write-Host ""
Write-Host "====================================================" -ForegroundColor Green
Write-Host "  Sucesso: Instância de $TenantName inicializada!    " -ForegroundColor Green
Write-Host "  Caminho: $tenantPath" -ForegroundColor Green
Write-Host "====================================================" -ForegroundColor Green
Write-Host "Próximos Passos:" -ForegroundColor Yellow
Write-Host "1. Configure o arquivo de variáveis de ambiente: $destEnv" -ForegroundColor Yellow
Write-Host "2. Adapte as preferências do cliente em: $destConfig" -ForegroundColor Yellow
Write-Host "3. Abra o arquivo de workspace no VS Code para iniciar o desenvolvimento." -ForegroundColor Yellow
