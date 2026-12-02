param(
  [Parameter(Mandatory=$true)][string]$Address
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$globalNpm = Split-Path -Parent (Get-Command genlayer -ErrorAction Stop).Source
$cli = Join-Path $globalNpm 'node_modules\genlayer\dist\index.js'
$hook = Join-Path $PSScriptRoot 'persist_tx.cjs'
$txLog = Join-Path $root 'proof\transactions.ndjson'
$fees = '{"distribution":{"leaderTimeunitsAllocation":"100","validatorTimeunitsAllocation":"200","rotations":["0"]}}'
$candidate = 'Accepted report R-001. Reviewer identity removed.'
if (-not (Test-Path -LiteralPath $cli)) { throw "GenLayer CLI entrypoint not found: $cli" }

function Invoke-Write {
  param([string]$Step, [string]$Method, [string[]]$Arguments = @())
  $env:RULE_COLLISION_TX_LOG = $txLog
  $env:RULE_COLLISION_STEP = $Step
  $nodeArgs = @('--require', $hook, $cli, 'write', $Address, $Method, '--fees', $fees)
  if ($Arguments.Count -gt 0) {
    $nodeArgs += '--args'
    $nodeArgs += $Arguments
  }
  & node @nodeArgs
  if ($LASTEXITCODE -ne 0) { throw "$Step failed with exit code $LASTEXITCODE." }
}

function Invoke-Read {
  param([string]$Method, [string[]]$Arguments = @())
  $nodeArgs = @($cli, 'call', $Address, $Method)
  if ($Arguments.Count -gt 0) {
    $nodeArgs += '--args'
    $nodeArgs += $Arguments
  }
  & node @nodeArgs
  if ($LASTEXITCODE -ne 0) { throw "Read $Method failed with exit code $LASTEXITCODE." }
}

Write-Host 'Use only the fixed synthetic fixture; no report bytes are published.'
Invoke-Write 'open-v1-full' 'open_review' @('REPORT-001', 'PUBLISH_FULL', '')
Invoke-Read 'get_review' @('REPORT-001', 'PUBLISH_FULL', '1')
Invoke-Write 'archive-independent' 'record_action' @('receipt-archive-v1', 'REPORT-001', 'ARCHIVE_INTERNAL', '')
Invoke-Read 'get_receipt' @('receipt-archive-v1')
Invoke-Write 'adjudicate-v1-full' 'adjudicate' @('REPORT-001', 'PUBLISH_FULL', '')
Invoke-Read 'get_finding' @('REPORT-001', 'PUBLISH_FULL', '1')
Invoke-Write 'deny-v1-full' 'record_action' @('receipt-full-v1', 'REPORT-001', 'PUBLISH_FULL', '')
Invoke-Read 'get_receipt' @('receipt-full-v1')
Invoke-Write 'near-miss' 'open_review' @('REPORT-NEAR-MISS-001', 'PUBLISH_FULL', '')
Invoke-Write 'near-miss-adjudicate' 'adjudicate' @('REPORT-NEAR-MISS-001', 'PUBLISH_FULL', '')
Invoke-Read 'get_finding' @('REPORT-NEAR-MISS-001', 'PUBLISH_FULL', '1')
Invoke-Write 'publish-v2' 'publish_v2'
Invoke-Read 'get_policy'
Invoke-Write 'open-v2-redacted' 'open_review' @('REPORT-001', 'PUBLISH_REDACTED', $candidate)
Invoke-Read 'get_review' @('REPORT-001', 'PUBLISH_REDACTED', '2')
Invoke-Write 'adjudicate-v2-redacted' 'adjudicate' @('REPORT-001', 'PUBLISH_REDACTED', $candidate)
Invoke-Read 'get_finding' @('REPORT-001', 'PUBLISH_REDACTED', '2')
Invoke-Write 'redacted-digest' 'record_action' @('receipt-redacted-v2', 'REPORT-001', 'PUBLISH_REDACTED', $candidate)
Invoke-Read 'get_receipt' @('receipt-redacted-v2')
Invoke-Write 'deny-v2-full' 'record_action' @('receipt-full-v2', 'REPORT-001', 'PUBLISH_FULL', '')
Invoke-Read 'get_receipt' @('receipt-full-v2')
Write-Host "Transaction hashes are flushed to $txLog before CLI receipt polling."
Write-Host 'Inspect outcomes; UNDETERMINED is protocol failure, not INSUFFICIENT.'

