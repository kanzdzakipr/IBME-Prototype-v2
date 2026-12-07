@echo off
setlocal
title IBME - Server Lokal
cd /d "%~dp0"
echo Membuka IBME di http://127.0.0.1:4532/agent-office
echo Biarkan jendela ini terbuka selama aplikasi digunakan.
if not exist "venv\Scripts\python.exe" (
  echo Runtime lokal tidak ditemukan. Jalankan SIAPKAN-RUNTIME.bat dahulu.
  pause
  exit /b 1
)
"venv\Scripts\python.exe" run_agent_lab.py
pause
