@echo off
REM Fraud Detection Agent Deployment Script for Windows
REM This script automates the import of tools and agent to watsonx Orchestrate

setlocal enabledelayedexpansion

echo.
echo ==========================================
echo   Fraud Detection Agent Deployment
echo ==========================================
echo.

REM Check if orchestrate CLI is installed
echo [INFO] Checking for orchestrate CLI...
where orchestrate >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] orchestrate CLI not found!
    echo Please install the IBM watsonx Orchestrate ADK first:
    echo   pip install ibm-watsonx-orchestrate
    exit /b 1
)
echo [SUCCESS] orchestrate CLI found
echo.

REM Check if .env file exists
echo [INFO] Checking for .env file...
if not exist ".env" (
    echo [WARNING] .env file not found
    echo Please create a .env file with your credentials.
    echo You can copy .env.example and fill in your values:
    echo   copy .env.example .env
    echo.
    set /p continue="Do you want to continue without .env? (y/N): "
    if /i not "!continue!"=="y" exit /b 1
) else (
    echo [SUCCESS] .env file found
)
echo.

REM Check if tools directory exists
echo [INFO] Checking for tools directory...
if not exist "tools" (
    echo [ERROR] tools directory not found!
    exit /b 1
)
echo [SUCCESS] tools directory found
echo.

REM Check if agent YAML exists
echo [INFO] Checking for agent configuration...
if not exist "fraud_detection_agent.yaml" (
    echo [ERROR] fraud_detection_agent.yaml not found!
    exit /b 1
)
echo [SUCCESS] Agent configuration found
echo.

echo ==========================================
echo   Step 1: Importing Tools
echo ==========================================
echo.

REM Import get_user_transactions tool
echo [INFO] Importing get_user_transactions tool...
orchestrate tools import -k python -f tools\get_user_transactions.py
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to import get_user_transactions tool
    exit /b 1
)
echo [SUCCESS] get_user_transactions tool imported successfully
echo.

REM Import get_risk_scores tool
echo [INFO] Importing get_risk_scores tool...
orchestrate tools import -k python -f tools\get_risk_scores.py
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to import get_risk_scores tool
    exit /b 1
)
echo [SUCCESS] get_risk_scores tool imported successfully
echo.

echo ==========================================
echo   Step 2: Importing Agent
echo ==========================================
echo.

REM Import agent
echo [INFO] Importing fraud_detection_agent...
orchestrate agents import -f fraud_detection_agent.yaml
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to import fraud_detection_agent
    exit /b 1
)
echo [SUCCESS] fraud_detection_agent imported successfully
echo.

echo ==========================================
echo   Step 3: Verification
echo ==========================================
echo.

REM List imported tools
echo [INFO] Listing imported tools...
echo.
orchestrate tools list | findstr /C:"get_user_transactions" /C:"get_risk_scores"
echo.

REM List imported agents
echo [INFO] Listing imported agents...
echo.
orchestrate agents list | findstr "fraud_detection_agent"
echo.

echo ==========================================
echo   Deployment Complete!
echo ==========================================
echo.
echo [SUCCESS] All components deployed successfully!
echo.
echo Next steps:
echo   1. Start the chat interface:
echo      orchestrate chat start
echo.
echo   2. Test the agent with a sample query:
echo      Analyze this transaction:
echo      - User ID: user_12345
echo      - Amount: $2,500
echo      - Country: RU
echo      - MCC: 7995
echo      - Merchant: Online Casino
echo.
echo   3. View agent details:
echo      orchestrate agents get fraud_detection_agent
echo.
echo   4. View tool details:
echo      orchestrate tools get get_user_transactions
echo      orchestrate tools get get_risk_scores
echo.

endlocal

@REM Made with Bob
