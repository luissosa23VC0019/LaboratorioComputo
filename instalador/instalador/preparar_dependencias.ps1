$ErrorActionPreference = "Stop"

$InstallerDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $InstallerDir
$Wheelhouse = Join-Path $InstallerDir "wheelhouse"
$Requirements = Join-Path $ProjectRoot "requirements.txt"

New-Item -ItemType Directory -Force -Path $Wheelhouse | Out-Null

py -3.10 -m pip download --only-binary=:all: -r $Requirements -d $Wheelhouse

Write-Host "Dependencias descargadas en: $Wheelhouse"
Write-Host "Coloca tambien el instalador de Python en: $(Join-Path $InstallerDir 'redist')"
