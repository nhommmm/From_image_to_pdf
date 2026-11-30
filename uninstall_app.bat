@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0"

set "NO_PAUSE=0"
for %%A in (%*) do (
    if /I "%%~A"=="/nopause" set "NO_PAUSE=1"
)

set "INSTALL_DIR=%LOCALAPPDATA%\Programs\FromNhomToPDF"
set "EXIT_CODE=0"

echo [1/3] Stopping FromNhomToPDF.exe (if running)...
taskkill /IM FromNhomToPDF.exe /F >nul 2>&1
cmd /c exit 0

echo [2/3] Removing Start Menu and Desktop shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\create_shortcuts.ps1" -Remove
if errorlevel 1 (
    echo [ERROR] Failed to remove shortcuts.
    set "EXIT_CODE=1"
    goto :done
)

echo [3/3] Removing installation folder "%INSTALL_DIR%"...
if exist "%INSTALL_DIR%" (
    rmdir /S /Q "%INSTALL_DIR%"
    if exist "%INSTALL_DIR%" (
        echo [ERROR] Unable to remove folder "%INSTALL_DIR%".
        set "EXIT_CODE=1"
        goto :done
    )
)

echo [OK] Uninstalled From Nhom To PDF.

:done
popd
if "%NO_PAUSE%"=="0" pause
exit /b %EXIT_CODE%
