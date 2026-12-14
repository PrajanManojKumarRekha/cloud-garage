# Lightweight CLI for cloud-testing/runner.js.
# Secrets stay in the process environment; they are never printed or passed with -e.

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$Services = @{
  user    = @('get-or-create-current-user')
  project = @('get-project-context')
}
$Workloads = @('smoke', 'baseline', 'stress', 'concurrent')
$Environments = @('dev-local', 'dev-cloud')

function Show-Help {
  @"
Cloud Garage k6 CLI

Usage:
  .\run.ps1 --help
  .\run.ps1 --list
  .\run.ps1 -Service <user|project> -Endpoint <name> [-Workload <name>] [-Environment <name>]

Defaults:
  -Environment  dev-local
  -Workload     smoke

Environments:
  dev-local   http://localhost:8080
  dev-cloud   DEV_CLOUD_BASE_URL from .env (shared; you must type YES to continue)

Services and endpoints:
  user      get-or-create-current-user    PUT  /api/v1/users/me
  project   get-project-context           GET  /api/v1/projects/{projectId}/context

Workloads:
  smoke      1 virtual user, 30s
  baseline   steady request rate (project default stays under the gateway limit)
  stress      rising request rate (project runs above 10/s will return 429s)
  concurrent  constant VUs (LOAD_VUS, default 10) for LOAD_DURATION (default 3m)

Concurrent examples (set MULTI_USER and LOAD_VUS in .env):
  Add MULTI_USER=true to .env.

  For 10 concurrent virtual users, set LOAD_VUS=10 in .env, then run:
  .\run.ps1 -Service project -Endpoint get-project-context -Workload concurrent -Environment dev-cloud

  For 25 concurrent virtual users, change to LOAD_VUS=25 in .env, then run:
  .\run.ps1 -Service project -Endpoint get-project-context -Workload concurrent -Environment dev-cloud

  For 50 concurrent virtual users, change to LOAD_VUS=50 in .env, then run:
  .\run.ps1 -Service project -Endpoint get-project-context -Workload concurrent -Environment dev-cloud

Multi-user (optional, from .env):
  MULTI_USER=true loads auth0-test-users.json and rotates 50 Auth0 users during the run.
  Use LOAD_RATE for total RPS across all users (not per user). See README.md.

Examples:
  .\run.ps1 -Service user -Endpoint get-or-create-current-user
  .\run.ps1 -Service project -Endpoint get-project-context -Workload baseline
  .\run.ps1 -Service project -Endpoint get-project-context -Workload baseline -Environment dev-cloud

.env is loaded automatically. Do not pass Auth0 secrets on the command line.
"@ | Write-Host
}

function Show-List {
  Write-Host 'Endpoints:'
  Write-Host '  user     get-or-create-current-user'
  Write-Host '  project  get-project-context'
  Write-Host ''
  Write-Host 'Workloads: smoke, baseline, stress, concurrent'
  Write-Host 'Environments: dev-local (default), dev-cloud'
}

function Fail([string]$Message) {
  Write-Host "Error: $Message" -ForegroundColor Red
  exit 1
}

function Import-DotEnv {
  $path = Join-Path $PSScriptRoot '.env'
  if (-not (Test-Path $path)) {
    Fail "Missing $path. Copy .env.example to .env and fill in Auth0 values."
  }
  Get-Content $path | ForEach-Object {
    $line = $_.Trim()
    if ($line.Length -eq 0 -or $line.StartsWith('#')) { return }
    $eq = $line.IndexOf('=')
    if ($eq -lt 1) { return }
    $name = $line.Substring(0, $eq).Trim()
    $value = $line.Substring($eq + 1).Trim().Trim('"').Trim("'")
    if ($name -notmatch '^[A-Za-z_][A-Za-z0-9_]*$') { return }
    Set-Item -Path "Env:$name" -Value $value
  }
}

$Service = $null
$Endpoint = $null
$Workload = 'smoke'
$Environment = 'dev-local'
$showHelp = $false
$showList = $false

for ($i = 0; $i -lt $args.Count; $i++) {
  $arg = $args[$i]
  switch -Regex ($arg) {
    '^(--help|-Help|-h)$' { $showHelp = $true; continue }
    '^(--list|-List)$' { $showList = $true; continue }
    '^-(Service|Endpoint|Workload|Environment)$' {
      $name = $Matches[1]
      $i++
      if ($i -ge $args.Count) {
        Fail "Missing value for -$name. Run .\run.ps1 --help"
      }
      Set-Variable -Name $name -Value $args[$i]
      continue
    }
    default {
      Fail "Unknown argument '$arg'. Run .\run.ps1 --help"
    }
  }
}

if ($showHelp) { Show-Help; exit 0 }
if ($showList) { Show-List; exit 0 }

if (-not $Service -or -not $Endpoint) {
  Fail "-Service and -Endpoint are required. Run .\run.ps1 --help"
}

if (-not $Services.ContainsKey($Service)) {
  Fail "Unknown service '$Service'. Use: $($Services.Keys -join ', ')"
}
if ($Services[$Service] -notcontains $Endpoint) {
  Fail "Unknown endpoint '$Endpoint' for $Service. Use: $($Services[$Service] -join ', ')"
}
if ($Workloads -notcontains $Workload) {
  Fail "Unknown workload '$Workload'. Use: $($Workloads -join ', ')"
}
if ($Environments -notcontains $Environment) {
  Fail "Unknown environment '$Environment'. Use: $($Environments -join ', ')"
}

if (-not (Get-Command k6 -ErrorAction SilentlyContinue)) {
  Fail "k6 is not on PATH. Install it from https://grafana.com/docs/k6/latest/set-up/install-k6/"
}

Import-DotEnv

if ($Environment -eq 'dev-cloud') {
  if (-not $env:DEV_CLOUD_BASE_URL) {
    Fail "DEV_CLOUD_BASE_URL is empty in .env."
  }
  Write-Host "dev-cloud hits the shared Azure gateway. Type YES to continue."
  $answer = Read-Host
  if ($answer -cne 'YES') {
    Fail "dev-cloud run cancelled."
  }
}

$k6Args = @(
  'run',
  '-e', "TARGET_ENV=$Environment",
  '-e', "SERVICE=$Service",
  '-e', "ENDPOINT=$Endpoint",
  '-e', "WORKLOAD=$Workload"
)
if ($Environment -eq 'dev-cloud') {
  $k6Args += @('-e', 'CONFIRM_SHARED_ENV=true')
}
foreach ($name in @('LOAD_VUS', 'LOAD_DURATION')) {
  $value = [Environment]::GetEnvironmentVariable($name)
  if ($value) {
    $k6Args += @('-e', "${name}=$value")
  }
}
$k6Args += 'runner.js'

Write-Host "k6 $Service / $Endpoint / $Workload / $Environment"
& k6 @k6Args
exit $LASTEXITCODE
