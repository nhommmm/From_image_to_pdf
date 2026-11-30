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
    echo [ERROR] Khong tim thay Python trong .venv: "%VENV_PY%"
    set "EXIT_CODE=1"
    goto :done
)

echo [1/4] Dong goi ung dung bang PyInstaller...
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
    echo [ERROR] PyInstaller that bai.
    set "EXIT_CODE=1"
    goto :done
)

if not exist "dist\FromNhomToPDF\FromNhomToPDF.exe" (
    echo [ERROR] Khong tim thay file thuc thi sau khi build: "dist\FromNhomToPDF\FromNhomToPDF.exe"
    set "EXIT_CODE=1"
    goto :done
)

echo [2/4] Dong tien trinh cu (neu dang chay) va xoa ban cai dat cu...
taskkill /IM FromNhomToPDF.exe /F >nul 2>&1
if exist "%INSTALL_DIR%" (
    rmdir /S /Q "%INSTALL_DIR%"
    if errorlevel 1 (
        echo [ERROR] Khong the xoa thu muc cai dat cu: "%INSTALL_DIR%"
        set "EXIT_CODE=1"
        goto :done
    )
)

echo [3/4] Sao chep ung dung vao "%INSTALL_DIR%"...
mkdir "%INSTALL_DIR%" >nul 2>&1
xcopy "dist\FromNhomToPDF\*" "%INSTALL_DIR%\" /E /I /Y /Q >nul
if errorlevel 1 (
    echo [ERROR] Sao chep file cai dat that bai.
    set "EXIT_CODE=1"
    goto :done
)

echo [4/4] Tao shortcut Start Menu va Desktop...
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\create_shortcuts.ps1" -InstallDir "%INSTALL_DIR%"
if errorlevel 1 (
    echo [ERROR] Tao shortcut that bai.
    set "EXIT_CODE=1"
    goto :done
)

echo [OK] Da cai dat thanh cong From Nhom To PDF tai "%INSTALL_DIR%".

:done
popd
if "%NO_PAUSE%"=="0" pause
exit /b %EXIT_CODE%
