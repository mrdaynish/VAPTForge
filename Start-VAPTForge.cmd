@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 goto fail
)
set "VFPY=.venv\Scripts\python.exe"
"%VFPY%" -c "import sys; sys.exit(sys.version_info < (3,10))"
if errorlevel 1 goto fail
"%VFPY%" -c "import fastapi,uvicorn,reportlab,defusedxml,Crypto,docx,cvss" >nul 2>nul
if errorlevel 1 (
    "%VFPY%" -m pip install -r requirements.txt
    if errorlevel 1 goto fail
)
"%VFPY%" -m vaptforge serve --open
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. Check Python 3.10+ and the error above.
pause
exit /b 1
