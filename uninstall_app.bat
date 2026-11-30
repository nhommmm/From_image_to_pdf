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

echo [1/3] Dong tien trinh FromNhomToPDF.exe (neu dang chay)...
taskkill /IM FromNhomToPDF.exe /F >nul 2>&1

echo [2/3] Xoa shortcut Start Menu va Desktop...
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\create_shortcuts.ps1" -Remove
if errorlevel 1 (
    echo [ERROR] Khong the xoa shortcut.
    set "EXIT_CODE=1"
    goto :done
)

echo [3/3] Xoa thu muc cai dat "%INSTALL_DIR%"...
if exist "%INSTALL_DIR%" (
    rmdir /S /Q "%INSTALL_DIR%"
    if errorlevel 1 (
        echo [ERROR] Khong the xoa thu muc "%INSTALL_DIR%".
        set "EXIT_CODE=1"
        goto :done
    )
)

echo [OK] Da go cai dat From Nhom To PDF.

:done
popd
if "%NO_PAUSE%"=="0" pause
exit /b %EXIT_CODE%
