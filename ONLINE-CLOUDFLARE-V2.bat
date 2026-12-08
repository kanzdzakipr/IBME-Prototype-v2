@echo off
setlocal
title IBME 2.0 - Online via Cloudflare Tunnel
cd /d "%~dp0"

echo ============================================================
echo   IBME 2.0 - ONLINE DEMO (Cloudflare Quick Tunnel)
echo   Dataset: 75 Jembatan BUJT Teranonimisasi (Koridor Alpha)
echo   Akun Demo: admin / admin123 (atau tombol 1-klik di Login)
echo ============================================================
echo.

set "PYEXE=%~dp0venv\Scripts\python.exe"
if not exist "%PYEXE%" set "PYEXE=%~dp0..\IBME-Prototype\venv\Scripts\python.exe"
if not exist "%PYEXE%" set "PYEXE=python"

set "CFEXE="
if exist "%~dp0tools\cloudflared.exe" set "CFEXE=%~dp0tools\cloudflared.exe"
if not defined CFEXE for /f "delims=" %%i in ('where cloudflared 2^>nul') do if not defined CFEXE set "CFEXE=%%i"
if not defined CFEXE if exist "C:\Program Files (x86)\cloudflared\cloudflared.exe" set "CFEXE=C:\Program Files (x86)\cloudflared\cloudflared.exe"
if not defined CFEXE if exist "C:\Program Files\Cloudflare\Cloudflared\cloudflared.exe" set "CFEXE=C:\Program Files\Cloudflare\Cloudflared\cloudflared.exe"

if not defined CFEXE (
  echo [ERROR] cloudflared belum ditemukan di komputer ini.
  echo Silakan pasang via PowerShell:
  echo   winget install --id Cloudflare.cloudflared -e
  pause
  exit /b 1
)

netstat -ano | findstr ":5050 " | findstr "LISTENING" >nul
if errorlevel 1 (
  echo [1/2] Menyalakan server lokal IBME 2.0 di port 5050...
  start "IBME 2.0 Server (Port 5050)" /min cmd /c "cd /d "%~dp0" && set PORT=5050 && "%PYEXE%" app.py"
  timeout /t 4 /nobreak >nul
) else (
  echo [1/2] Server lokal IBME 2.0 sudah berjalan di port 5050.
)

echo [2/2] Membuka Cloudflare Tunnel...
echo       Tunggu beberapa detik, lalu bagikan link https://xxxx.trycloudflare.com
echo       (Tekan Ctrl+C untuk mematikan akses online kapan saja)
echo.
"%CFEXE%" tunnel --url http://127.0.0.1:5050
pause
