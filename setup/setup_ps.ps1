#Requires -Version 5.1
<#
.SYNOPSIS
    Installs the delegate CLI tool. Works on Windows, Linux, and macOS.
#>

$ErrorActionPreference = "Stop"

Write-Host "Checking Python..."

$python = $null
foreach ($cmd in @("python3", "python")) {
    try {
        $ok = & $cmd -c "import sys; print(sys.version_info >= (3,9))" 2>$null
        if ($ok -eq "True") {
            $ver = & $cmd --version 2>&1
            $python = $cmd
            Write-Host "  Found $ver"
            break
        }
    } catch { }
}

if (-not $python) {
    Write-Host "Python 3.9 or newer is required. Install from https://python.org" -ForegroundColor Red
    exit 1
}

$scriptDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Write-Host "Installing from $scriptDir ..."
& $python -m pip install -e $scriptDir --quiet

if ($LASTEXITCODE -ne 0) {
    Write-Host "pip install failed." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Done. Run 'delegate' from any terminal."
