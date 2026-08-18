param(
    [string]$PythonExe
)

$ErrorActionPreference = "Stop"

$buildDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $buildDirectory
$venvPython = if ($PythonExe) { $PythonExe } else { Join-Path $projectRoot ".venv\Scripts\python.exe" }
$specPath = Join-Path $buildDirectory "ImageFader.spec"
$workPath = Join-Path $buildDirectory "pyinstaller"
$distPath = Join-Path $projectRoot "dist"

if (-not (Test-Path -LiteralPath $venvPython -PathType Leaf)) {
    throw "Virtual environment not found. Create .venv and install requirements-dev.txt first."
}

Push-Location $projectRoot
try {
    $runningApp = Get-Process -Name "ImageFader" -ErrorAction SilentlyContinue
    if ($runningApp) {
        throw "ImageFader.exe is running. Close it before rebuilding."
    }

    & $venvPython -c "import struct; raise SystemExit(0 if struct.calcsize('P') * 8 == 64 else 1)"
    if ($LASTEXITCODE -ne 0) {
        throw "A 64-bit Python interpreter is required for the Windows x64 build."
    }

    & $venvPython -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) {
        throw "Tests failed with exit code $LASTEXITCODE"
    }

    & $venvPython -m PyInstaller --clean --noconfirm --distpath $distPath --workpath $workPath $specPath
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE"
    }

    $exePath = Join-Path $distPath "ImageFader.exe"
    if (-not (Test-Path -LiteralPath $exePath)) {
        throw "Build finished but the executable was not found: $exePath"
    }

    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $exePath).Hash.ToLowerInvariant()
    $checksumPath = Join-Path $distPath "SHA256SUMS.txt"
    "$hash  ImageFader.exe" | Set-Content -LiteralPath $checksumPath -Encoding ascii

    Write-Host "Build completed: $exePath" -ForegroundColor Green
    Write-Host "SHA-256: $hash" -ForegroundColor Green
}
finally {
    Pop-Location
}
