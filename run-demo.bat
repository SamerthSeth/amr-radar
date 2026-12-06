@echo off
setlocal
cd /d "%~dp0frontend"
if not exist node_modules (
  echo Installing AMR Radar dependencies...
  call npm ci
  if errorlevel 1 exit /b 1
)
echo Starting AMR Radar. Keep this window open while using the site.
call npm run dev
