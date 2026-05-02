#!/bin/bash

# setup_all.sh
# Complete setup for watsonx Orchestrate resources and Confluent ingestor UI

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Load environment variables from .env file if it exists
if [ -f "$SCRIPT_DIR/.env" ]; then
    echo "Loading environment variables from .env file..."
    set -a  # automatically export all variables
    source "$SCRIPT_DIR/.env"
    set +a
    echo "✅ Environment variables loaded"
    echo ""
fi

echo "=========================================="
echo "  Complete watsonx Orchestrate Setup"
echo "=========================================="
echo ""
echo "This script will guide you through:"
echo "  1. Environment activation"
echo "  2. Fraud API connection setup"
echo "  3. Credential setup"
echo "  4. Tool import"
echo "  5. Agent import"
echo "  6. Confluent testcase ingestor UI startup"
echo ""

if [ ! -f "$SCRIPT_DIR/setup_environment.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/setup_environment.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/setup_credentials.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/setup_credentials.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/import_tools.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/import_tools.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/import_agents.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/import_agents.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/setup_fraud_api.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/setup_fraud_api.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/start_confluent_ingestor.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/start_confluent_ingestor.sh"
    exit 1
fi

echo "Starting complete setup..."
echo ""

echo "=========================================="
echo "  Step 1/6: Activating Environment"
echo "=========================================="
echo ""

# Check if orchestrate CLI is installed
if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' CLI not found."
    echo "Please install watsonx Orchestrate ADK first:"
    echo "  pip install ibm-watsonx-orchestrate"
    exit 1
fi

# Check for environment variables first
if [[ -n "${WXO_BASE_URL:-}" ]] && [[ -n "${WXO_API_KEY:-}" ]]; then
    echo "✅ Found WXO_BASE_URL and WXO_API_KEY in environment"
    SERVICE_URL="$WXO_BASE_URL"
    API_KEY="$WXO_API_KEY"
    echo "   Using URL: $SERVICE_URL"
    echo ""
else
    echo "Environment variables not found. Please provide credentials:"
    echo ""
    read -p "Enter service instance URL (e.g., https://your-instance.watsonx.ibm.com): " SERVICE_URL
    read -sp "Enter API key: " API_KEY
    echo ""
    echo ""
fi

# Check for active environment
echo "Checking for active environment..."
ACTIVE_ENV=$(orchestrate env list 2>&1 | grep -i "active" || echo "")

if [[ -n "$ACTIVE_ENV" ]]; then
    echo ""
    echo "Active environment found:"
    echo "$ACTIVE_ENV"
    echo ""
    read -p "Do you want to use the active environment? (y/n): " USE_ACTIVE
    if [[ $USE_ACTIVE =~ ^[Yy]$ ]]; then
        echo "✅ Using active environment"
        echo ""
    else
        read -p "Enter the name of the environment to activate: " ENV_NAME
        orchestrate env activate "$ENV_NAME"
        echo "✅ Environment '$ENV_NAME' activated"
        echo ""
    fi
else
    echo ""
    echo "No active environment found."
    echo ""
    read -p "Enter environment name to activate or create: " ENV_NAME
    
    # Try to activate first
    if orchestrate env activate "$ENV_NAME" 2>/dev/null; then
        echo "✅ Environment '$ENV_NAME' activated"
        echo ""
    else
        # If activation fails, create new environment
        echo ""
        echo "Environment '$ENV_NAME' not found. Creating new environment..."
        orchestrate env add -n "$ENV_NAME" -u "$SERVICE_URL" --activate
        echo "✅ Environment '$ENV_NAME' created and activated"
        echo ""
    fi
fi

# Authenticate with API key
echo "Authenticating with API key..."
export WXO_API_KEY="$API_KEY"
echo "✅ API key configured"
echo ""

echo "Step 2/6: Setting up Fraud API connection"
bash "$SCRIPT_DIR/setup_fraud_api.sh"
echo ""

echo "Step 3/6: Setting up credentials"
bash "$SCRIPT_DIR/setup_credentials.sh"
echo ""

echo "Step 4/6: Importing tools"
bash "$SCRIPT_DIR/import_tools.sh"
echo ""

echo "Step 5/6: Importing agents"
bash "$SCRIPT_DIR/import_agents.sh"
echo ""

echo "Step 6/6: Starting Confluent testcase ingestor UI"
bash "$SCRIPT_DIR/start_confluent_ingestor.sh"
echo ""

echo "=========================================="
echo "✅ Complete setup finished!"
echo "=========================================="
echo ""
echo "Completed:"
echo "  - watsonx Orchestrate environment activated"
echo "  - Fraud API connection configured"
echo "  - Gmail and/or ServiceNow credential setup"
echo "  - Python tool import"
echo "  - Native agent import"
echo "  - Confluent testcase ingestor UI started"
echo ""
echo "Next steps:"
echo "  - Run 'orchestrate tools list' to verify imported tools"
echo "  - Run 'orchestrate agents list' to verify imported agents"
echo "  - Open http://${FRAUD_INGEST_UI_HOST:-127.0.0.1}:${FRAUD_INGEST_UI_PORT:-8765} to ingest a testcase"
echo ""
echo "Environment variables used:"
echo "  - WXO_BASE_URL: ${WXO_BASE_URL:-not set}"
echo "  - WXO_API_KEY: ${WXO_API_KEY:+***set***}"
echo "  - KAFKA_BOOTSTRAP_SERVERS: ${KAFKA_BOOTSTRAP_SERVERS:-not set}"
echo "  - FRAUD_BRAIN_AGENT_ID: ${FRAUD_BRAIN_AGENT_ID:-not set}"

# Made with Bob
