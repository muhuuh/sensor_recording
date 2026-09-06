param([Parameter(Mandatory=$true)][string]$ReportPath)
$ErrorActionPreference = 'Stop'
$rigReport = Get-Content -LiteralPath $ReportPath -Raw | ConvertFrom-Json
if ($rigReport.status -ne 'ready_for_manual_start') { throw 'Preparation has not passed.' }
$rigRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
Set-Location -LiteralPath $rigRoot
$null = Get-Command python -CommandType Application -ErrorAction Stop
$rigCommand = 'python scripts/ops/rig_control.py start --seconds 0 --snapshot-interval 10; if ($LASTEXITCODE -eq 0) { python scripts/ops/rig_control.py watch }'
Write-Host ''
Write-Host 'Pi preparation passed. No experiment is recording yet.' -ForegroundColor Green
Write-Host ('30-second test: ' + $rigReport.test_run_id)
Write-Host 'Copy and paste this command when YOU are ready to start:'
Write-Host $rigCommand -ForegroundColor Cyan
Write-Host ''
Write-Host 'Ctrl+C closes the viewer only. To stop and save later:'
Write-Host 'python scripts/ops/rig_control.py stop'
$rigMarker = Join-Path (Split-Path -Parent $ReportPath) 'terminal_ready.json'
[pscustomobject]@{pid=$PID; cwd=(Get-Location).Path; ready=$true; manual_command=$rigCommand} | ConvertTo-Json | Set-Content -LiteralPath $rigMarker -Encoding UTF8
