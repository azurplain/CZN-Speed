$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
Set-Location $PSScriptRoot

$VenvPy = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$VenvPyw = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
$Entry = Join-Path $PSScriptRoot 'controller_native.py'

if (-not (Test-Path $VenvPy)) {
    python -m venv (Join-Path $PSScriptRoot '.venv')
}

& $VenvPy -c "import customtkinter" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $VenvPy -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
}

& $VenvPyw $Entry
