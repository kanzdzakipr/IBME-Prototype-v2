@echo off
setlocal
title IBME 2.0 - Intelligent Bridge Maintenance Ecosystem
cd /d "%~dp0"
echo ============================================================
echo   IBME 2.0 - Intelligent Bridge Maintenance Ecosystem
echo   Dataset Demo: 75 Jembatan BUJT Teranonimisasi (Koridor Alpha)
echo   URL: http://127.0.0.1:5050
echo   Akun Demo: admin / admin123  (atau klik 1-tombol di Login)
echo ============================================================
echo.

set "PYEXE=%~dp0venv\Scripts\python.exe"
if not exist "%PYEXE%" set "PYEXE=%~dp0..\IBME-Prototype\venv\Scripts\python.exe"
if not exist "%PYEXE%" set "PYEXE=python"

set PORT=5050
start "" http://127.0.0.1:5050
"%PYEXE%" app.py
pause
