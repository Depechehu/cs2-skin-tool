# Build standalone cs2-skin-tool.exe with PyInstaller (Windows + Python 3.10+).
# Run from PowerShell:  .\scripts\build_exe.ps1
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location -LiteralPath $root

python -m pip install --disable-pip-version-check --quiet pyinstaller
if ($LASTEXITCODE -ne 0) { throw "PyInstaller install failed" }

python -m PyInstaller --noconfirm --clean --onefile --name "cs2-skin-tool" `
    --add-data "cs2_skin_tool/data;cs2_skin_tool/data" `
    --paths "." `
    "cs2_skin_tool/__main__.py"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

$exe = Join-Path $root "dist\cs2-skin-tool.exe"
if (-not (Test-Path -LiteralPath $exe)) { throw "EXE not found: $exe" }

$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $exe).Hash.ToLower()
$shaFile = "$exe.sha256"
"$hash  cs2-skin-tool.exe" | Set-Content -Encoding ascii -LiteralPath $shaFile

"OK: $exe"
"Size: $((Get-Item -LiteralPath $exe).Length) bytes"
"SHA-256: $hash"
