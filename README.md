# Orifice Calculator (Android)

Steam flow through an orifice plate from differential pressure, or from
pressures before and after the plate. Pure Python (Kivy) with built-in
IAPWS-IF97 steam tables, so it works offline.

## Build the APK (easiest: GitHub, no local setup)
1. Create a new GitHub repository and upload everything in this folder
   (including the hidden `.github` folder).
2. Open the **Actions** tab -> **Build Android APK** -> **Run workflow**
   (it also runs on every push to `main`).
3. After ~20-40 minutes, open the finished run and download the
   **OrificeCalculator-apk** artifact. Unzip it and copy the `.apk` to your phone.
4. On the phone, allow "Install unknown apps" for your file manager and install.

## Build locally (Linux / WSL2 / Google Colab)
    pip install buildozer "cython<3.1"
    buildozer -v android debug
The APK appears in `bin/`.

## Run on a PC for testing
    pip install kivy
    python main.py

## Files
- `main.py`          - Android UI (Kivy)
- `orifice_core.py`  - flow calculation (ISO 5167-2, Reader-Harris/Gallagher C)
- `steam_if97.py`    - steam density, viscosity, kappa (IAPWS-IF97 region 2)
- `buildozer.spec`   - Android build settings
