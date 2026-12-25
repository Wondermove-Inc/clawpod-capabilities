# powershell -ExecutionPolicy Bypass -File 3d-kit\kit\step.ps1 NAME FILE.py [-Wait 100]    send FILE.py as step NAME and print the answer
# without FILE.py: go on waiting for a step that takes long
param([string]$Name, [string]$File, [int]$Wait = 100)
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$live = Join-Path (Split-Path (Split-Path $PSCommandPath)) 'live'
$in = Join-Path $live "in\$Name.py"; $out = Join-Path $live "out\$Name.txt"; $ready = Join-Path $live 'ready'
$id = 0
if (Test-Path $ready) { $id = [int]((Get-Content $ready) -replace '.*pid ', '') }
if (-not $id -or -not (Get-Process -Id $id -ErrorAction SilentlyContinue)) { 'no live session is running: start it again, its steps come back by themselves'; exit 1 }
if ($File) { New-Item -ItemType Directory -Force (Split-Path $in) | Out-Null; Copy-Item $File "$in.part"; Move-Item -Force "$in.part" $in }
$end = (Get-Date).AddSeconds($Wait)
while (((Test-Path $in) -or -not (Test-Path $out)) -and (Get-Date) -lt $end) {
  if (-not (Get-Process -Id $id -ErrorAction SilentlyContinue)) { 'the session ended while it worked on this step; start it again: all earlier steps come back'; exit 1 }
  Start-Sleep -Milliseconds 200
}
if (-not (Test-Path $in) -and (Test-Path $out)) { Get-Content $out -Encoding UTF8 }
else { "still working. Go on waiting: the same command without the file. Hung? Stop-Process -Id $id -Force, then start the session again: all earlier steps come back" }
