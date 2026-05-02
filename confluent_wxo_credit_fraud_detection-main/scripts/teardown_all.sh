#!/bin/bash

# teardown_all.sh
# Complete teardown for imported agents, tools, and credentials

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================="
echo "  Complete watsonx Orchestrate Teardown"
echo "=========================================="
echo ""
echo "This script will:"
echo "  1. Remove imported agents"
echo "  2. Remove imported tools"
echo "  3. Remove configured credentials"
echo "  4. Remove fraud API connection"
echo ""
echo "Local helper files such as .env and .ngrok.pid are intentionally preserved."
echo ""

if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' command not found."
    echo "Run ./scripts/setup_environment.sh first."
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/teardown_agents.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/teardown_agents.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/teardown_tools.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/teardown_tools.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/teardown_credentials.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/teardown_credentials.sh"
    exit 1
fi

if [ ! -f "$SCRIPT_DIR/teardown_fraud_api.sh" ]; then
    echo "❌ Missing script: $SCRIPT_DIR/teardown_fraud_api.sh"
    exit 1
fi

echo "Starting full teardown..."
echo ""

echo "Step 1/4: Removing agents"
bash "$SCRIPT_DIR/teardown_agents.sh"
echo ""

echo "Step 2/4: Removing tools"
bash "$SCRIPT_DIR/teardown_tools.sh"
echo ""

echo "Step 3/4: Removing credentials"
printf '3\n' | bash "$SCRIPT_DIR/teardown_credentials.sh"
echo ""

echo "Step 4/4: Removing fraud API connection"
printf 'y\n' | bash "$SCRIPT_DIR/teardown_fraud_api.sh"
echo ""

echo "=========================================="
echo "✅ Complete teardown finished!"
echo "=========================================="
echo ""
echo "Removed:"
echo "  - Imported native agents"
echo "  - Imported Python tools"
echo "  - Gmail and ServiceNow connections"
echo "  - Fraud API connection"
echo ""
echo "Preserved:"
echo "  - scripts/.env"
echo "  - scripts/.ngrok.pid"

# Made with Bob
