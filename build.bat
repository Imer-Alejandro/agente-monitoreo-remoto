@echo off
title AgenteMonitoreo - Build Python
echo.
echo ======================================================
echo    Agente Monitoreo Remoto - Build Python
echo ======================================================
echo.

echo [1] Instalando dependencias de Python...
call python -m pip install requests psutil pywin32 pyinstaller
if %errorlevel% neq 0 (
    echo [ERROR] Fallo la instalacion de dependencias PIP
    pause
    exit /b 1
)
echo OK
echo.

echo [2] Compilando con PyInstaller...
call python -m PyInstaller --noconsole --onefile main.py --name AgenteMonitoreo
if %errorlevel% neq 0 (
    echo [ERROR] Pyinstaller fallo
    pause
    exit /b 1
)
echo OK - dist\AgenteMonitoreo.exe creado
echo.

echo [3] Buscando Inno Setup...
set ISCC=""
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set ISCC="C:\Program Files\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set ISCC="%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if %ISCC%=="" (
    echo [ERROR] No se encontro Inno Setup 6 instalado.
    pause
    exit /b 1
)

echo [4] Compilando Instalador final...
%ISCC% "AgenteMonitoreo.iss"
if %errorlevel% neq 0 (
    echo [ERROR] Inno Setup fallo.
    pause
    exit /b 1
)

echo.
echo ================================================
echo        BUILD COMPLETADO EXITOSAMENTE
echo ================================================
echo Instalador creado en carpeta Output\
pause
