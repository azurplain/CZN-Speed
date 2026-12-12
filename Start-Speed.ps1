$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
& (Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe') (Join-Path $PSScriptRoot 'controller_native.py')
