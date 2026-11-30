@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0"

set "NO_PAUSE=0"
for %%A in (%*) do (
    if /I "%%~A"=="/nopause" set "NO_PAUSE=1"
)

set "VENV_PY=.venv\Scripts\python.exe"
set "INSTALL_DIR=%LOCALAPPDATA%\Programs\FromNhomToPDF"
set "EXIT_CODE=0"

if not exist "%VENV_PY%" (
    echo [ERROR] Python executable not found in .venv: "%VENV_PY%"
    set "EXIT_CODE=1"
    goto :done
)

echo [1/4] Packaging application with PyInstaller...
"%VENV_PY%" -m PyInstaller ^
    --onedir ^
    --windowed ^
    --noconfirm ^
    --name "FromNhomToPDF" ^
    --icon "assets\app_icon.ico" ^
    --add-data "assets\app_icon.ico;assets" ^
    --collect-all pillow_heif ^
    --exclude-module PySide6.QtWebEngineCore ^
    --exclude-module PySide6.QtWebEngineWidgets ^
    --exclude-module PySide6.QtWebEngineQuick ^
    --exclude-module PySide6.QtPdf ^
    --exclude-module PySide6.QtQuick ^
    --exclude-module PySide6.QtQml ^
    --exclude-module PySide6.QtMultimedia ^
    --exclude-module PySide6.Qt3DCore ^
    "main.py"
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    set "EXIT_CODE=1"
    goto :done
)

if not exist "dist\FromNhomToPDF\FromNhomToPDF.exe" (
    echo [ERROR] Built executable not found: "dist\FromNhomToPDF\FromNhomToPDF.exe"
    set "EXIT_CODE=1"
    goto :done
)

echo [2/4] Stopping running instance (if any) and removing previous installation...
taskkill /IM FromNhomToPDF.exe /F >nul 2>&1
cmd /c exit 0
if exist "%INSTALL_DIR%" (
    rmdir /S /Q "%INSTALL_DIR%"
    if exist "%INSTALL_DIR%" (
        echo [ERROR] Unable to remove existing installation folder: "%INSTALL_DIR%"
        set "EXIT_CODE=1"
        goto :done
    )
)

echo [3/4] Copying application files to "%INSTALL_DIR%"...
mkdir "%INSTALL_DIR%" >nul 2>&1
xcopy "dist\FromNhomToPDF\*" "%INSTALL_DIR%\" /E /I /Y /Q >nul
if errorlevel 1 (
    echo [ERROR] Failed to copy application files.
    set "EXIT_CODE=1"
    goto :done
)

echo [4/4] Creating Start Menu and Desktop shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\create_shortcuts.ps1" -InstallDir "%INSTALL_DIR%"
if errorlevel 1 (
    echo [ERROR] Failed to create shortcuts.
    set "EXIT_CODE=1"
    goto :done
)

echo [OK] Successfully installed From Nhom To PDF at "%INSTALL_DIR%".

:done
popd
if "%NO_PAUSE%"=="0" pause
exit /b %EXIT_CODE%
