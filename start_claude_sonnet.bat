@echo off
echo Starting Claude Sonnet 4 Replica Agent...
echo Powered by GLM 4.5 - No paid APIs required!
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if required packages are installed
echo Checking dependencies...
python -c "import torch; import transformers; import langchain" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install -r requirements.txt
)

REM Run the Claude Sonnet 4 replica
echo.
echo ================================
echo  Claude Sonnet 4 Replica Agent
echo ================================
echo.
python run_claude_agent.py %*

if errorlevel 1 (
    echo.
    echo ERROR: Agent failed to start
    echo Check the log files for more information
    pause
)
