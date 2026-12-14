param(
    [string]$PythonExe = $env:EDURAG_PYTHON
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

if (-not $PythonExe) {
    $PythonExe = (Get-Command python -ErrorAction Stop).Source
}
if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    throw "Python interpreter not found: $PythonExe"
}

Set-Location -LiteralPath $projectRoot
& $PythonExe -m unittest discover -s tests -v
