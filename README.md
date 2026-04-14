# Binary R/W

Desktop app Python + PySide6 untuk membuat dan membaca file konfigurasi biner ESP32 berbasis profile JSON.

## Run (Dev)

1. Install dependency:
   - `pip install -r requirements.txt`
2. Jalankan aplikasi:
   - `python -m app.main`

## Struktur Folder

```text
app/
  core/
    app_paths.py
    struct_builder.py
    serializer.py
    deserializer.py
  ui/
    assets/
      feather.svg
    main_window.py
    pages.py
  profiles/
    ConfigLsm.json
  main.py
installer/
  BinaryRW.nsi
  build-installer.ps1
  output/
```

## Build EXE + NSIS Installer (All Users)

Prasyarat:
- NSIS terpasang dan `makensis` ada di `PATH`
- Python environment aktif

Build otomatis:

```powershell
powershell -ExecutionPolicy Bypass -File .\installer\build-installer.ps1 -AppVersion 1.0.0
```

Output:
- EXE: `dist/Binary R-W/Binary R-W.exe`
- Installer: `installer/output/Binary R-W-Setup-1.0.0.exe`

## Lokasi Instalasi dan Data

- Lokasi install default (all users):
  - `C:\Program Files\Binary R-W`
- Lokasi profile shared (all users):
  - `C:\ProgramData\Binary R-W\profiles`

Catatan:
- Saat app terpasang di `Program Files`, profile manager akan menulis ke `ProgramData` agar writable.
- Saat mode dev (folder project writable), profile tetap memakai `app/profiles`.

## Uninstaller

- Terdaftar di Apps & Features (Windows).
- Juga tersedia di:
  - `C:\Program Files\Binary R-W\Uninstall.exe`
- Saat uninstall, installer akan menanyakan apakah data profile di `ProgramData` ikut dihapus.
