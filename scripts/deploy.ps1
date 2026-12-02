param(
  [Parameter(Mandatory=$true)][string]$ExpectedNetwork
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$globalNpm = Split-Path -Parent (Get-Command genlayer -ErrorAction Stop).Source
$cli = Join-Path $globalNpm 'node_modules\genlayer\dist\index.js'
$hook = Join-Path $PSScriptRoot 'persist_tx.cjs'
$txLog = Join-Path $root 'proof\transactions.ndjson'
$networkInfo = (& genlayer network info 2>&1 | Out-String)
if ($LASTEXITCODE -ne 0) { throw 'Could not inspect the configured GenLayer network.' }
$alias = [regex]::Match($networkInfo, "alias:\s*'([^']+)'").Groups[1].Value
if (-not $alias -or $alias -ne $ExpectedNetwork) {
  throw "Configured network alias '$alias' does not match required '$ExpectedNetwork'."
}
if (-not (Test-Path -LiteralPath $cli)) { throw "GenLayer CLI entrypoint not found: $cli" }
$env:RULE_COLLISION_TX_LOG = $txLog
$env:RULE_COLLISION_STEP = 'deploy'
$fees = '{"distribution":{"leaderTimeunitsAllocation":"100","validatorTimeunitsAllocation":"200","rotations":["0"]}}'
$nodeArgs = @('--require', $hook, $cli, 'deploy', '--contract', (Join-Path $root 'contracts\rule_collision.py'), '--fees', $fees)
& node @nodeArgs
if ($LASTEXITCODE -ne 0) { throw "Deployment command failed with exit code $LASTEXITCODE." }
Write-Host "Deployment transaction hash persisted in $txLog before receipt polling."

