# Resolve the checkout from this script so launchers also work from another directory.
$AutoBoundRoot = Split-Path -Parent $PSScriptRoot
$AutoBoundCli = Join-Path $AutoBoundRoot 'ab.py'
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
& $python -c 'import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)'
if ($LASTEXITCODE) {throw 'Python 3.11+ is required'}
