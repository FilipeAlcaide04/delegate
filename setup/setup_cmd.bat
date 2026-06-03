@echo off
setlocal

echo Checking Python...

python -c "import sys; exit(0 if sys.version_info >= (3,9) else 1)" 2>nul
if %errorlevel% neq 0 (
    python3 -c "import sys; exit(0 if sys.version_info >= (3,9) else 1)" 2>nul
    if %errorlevel% neq 0 (
        echo Python 3.9 or newer is required. Install from https://python.org
        exit /b 1
    )
    set PYTHON=python3
) else (
    set PYTHON=python
)

for /f "tokens=*" %%v in ('%PYTHON% --version 2^>^&1') do echo   Found %%v

echo Installing from %~dp0.. ...
%PYTHON% -m pip install -e "%~dp0.." --quiet
if %errorlevel% neq 0 (
    echo pip install failed.
    exit /b 1
)

echo.
echo Done. Run 'delegate' from any terminal.
endlocal
