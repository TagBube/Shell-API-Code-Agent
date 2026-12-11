# Baut die Launcher-Exe (PyInstaller) und danach den Installer (Inno Setup).
# Voraussetzung: launcher\.venv mit Abhängigkeiten, ein saca-Wheel in ..\dist
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$py = Join-Path $root ".venv\Scripts\python.exe"
$wheel = Get-ChildItem (Join-Path $repo "dist") -Filter "saca-*.whl" | Sort-Object Name | Select-Object -Last 1
if (-not $wheel) { throw "Kein saca-Wheel in dist gefunden." }
$stage = Join-Path $root "build\wheels"
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory $stage | Out-Null
Copy-Item $wheel.FullName $stage

& $py -m PyInstaller --noconfirm --clean --windowed --name saca-launcher `
  --icon (Join-Path $repo "assets\icon.ico") `
  --paths (Join-Path $root "src") `
  --add-data "$(Join-Path $root 'src\saca_launcher\ui');saca_launcher\ui" `
  --add-data "$(Join-Path $repo 'assets\icon.ico');." `
  --add-data "$stage;wheels" `
  --collect-all webview --collect-all winpty --collect-submodules keyring.backends `
  --distpath (Join-Path $root "build\dist") --workpath (Join-Path $root "build\work") --specpath (Join-Path $root "build") `
  (Join-Path $PSScriptRoot "entry.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller fehlgeschlagen" }

foreach ($need in @("winpty\OpenConsole.exe", "winpty\conpty.dll", "saca_launcher\ui\index.html", "wheels")) {
  if (-not (Test-Path (Join-Path $root "build\dist\saca-launcher\_internal\$need"))) { throw "Im Paket fehlt: $need" }
}

$iscc = Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"
& $iscc "/DAppVersion=$($wheel.Name -replace '^saca-([^-]+)-.*$','$1')" "/DSourceDir=$(Join-Path $root 'build\dist\saca-launcher')" "/DRepoDir=$repo" (Join-Path $PSScriptRoot "saca.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup fehlgeschlagen" }
