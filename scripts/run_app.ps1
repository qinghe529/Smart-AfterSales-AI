param(
    [string]$PythonExe = $env:EDURAG_PYTHON,
    [string]$HostAddress = "0.0.0.0",
    [int]$Port = 8080
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

if (-not $PythonExe) {
    $PythonExe = (Get-Command python -ErrorAction Stop).Source
}
if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    throw "Python interpreter not found: $PythonExe"
}

$env:HOST = $HostAddress
$env:PORT = "$Port"
Set-Location -LiteralPath $projectRoot
& $PythonExe "app.py"
