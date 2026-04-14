param(
    [string]$AppVersion = "1.0.0"
)

$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\.."

Write-Host "==> Build EXE with PyInstaller"
python -m pip install --upgrade pip
python -m pip install pyinstaller

python -m PyInstaller `
  --noconfirm `
  --windowed `
  --name "Binary R-W" `
  --add-data "app/profiles;app/profiles" `
  --add-data "app/ui/assets;app/ui/assets" `
  app/main.py

Write-Host "==> Build NSIS installer"

function Get-MakensisPath {
    $cmd = Get-Command makensis -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }
    $candidates = @(
        "${env:ProgramFiles(x86)}\NSIS\makensis.exe"
        "$env:ProgramFiles\NSIS\makensis.exe"
        "${env:LocalAppData}\Programs\NSIS\makensis.exe"
    )
    foreach ($p in $candidates) {
        if ($p -and (Test-Path -LiteralPath $p)) {
            return $p
        }
    }
    return $null
}

$makensis = Get-MakensisPath
if (-not $makensis) {
    throw @"
makensis tidak ditemukan (tidak di PATH dan tidak di lokasi standar).

Yang bisa dilakukan:
1) Tambahkan NSIS ke PATH, misalnya:
   C:\Program Files (x86)\NSIS
2) Atau jalankan makensis manual:
   & 'C:\Program Files (x86)\NSIS\makensis.exe' /DAPP_VERSION=$AppVersion installer\BinaryRW.nsi
"@
}

Write-Host "Menggunakan: $makensis"

if (-not (Test-Path "installer/output")) {
    New-Item -ItemType Directory -Path "installer/output" | Out-Null
}

& $makensis "/DAPP_VERSION=$AppVersion" "installer/BinaryRW.nsi"
Write-Host "Selesai. Installer ada di folder installer/output"
