#!/bin/bash

# setup_fraud_api.sh
# Script to configure the fraud API connection in watsonx Orchestrate

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================="
echo "  Fraud API Connection Setup"
echo "=========================================="
echo ""

# Load environment variables from .env file if it exists
if [ -f "$SCRIPT_DIR/.env" ]; then
    echo "Loading environment variables from .env file..."
    set -a  # automatically export all variables
    source "$SCRIPT_DIR/.env"
    set +a
    echo "✅ Environment variables loaded"
    echo ""
fi

# Check if orchestrate CLI is installed
if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' CLI not found."
    echo "Please install watsonx Orchestrate ADK first:"
    echo "  pip install ibm-watsonx-orchestrate"
    exit 1
fi

echo "Configuring fraud API connection..."
echo ""

# Check for FRAUD_API_URL in environment
if [[ -n "${FRAUD_API_URL:-}" ]]; then
    echo "✅ Found FRAUD_API_URL in environment"
    API_URL="$FRAUD_API_URL"
    echo "   Using URL: $API_URL"
    echo ""
else
    echo "FRAUD_API_URL not found in environment."
    echo ""
    read -p "Enter Fraud API URL (e.g., https://your-ngrok-url.ngrok-free.app): " API_URL
    echo ""
fi

APP_ID="fraud-api-config"

echo ""
echo "Adding fraud-api-config connection..."
orchestrate connections add --app-id "$APP_ID" 2>/dev/null || echo "Connection already exists, continuing..."

echo ""
echo "Configuring fraud-api-config connection for draft environment..."
orchestrate connections configure \
  --app-id "$APP_ID" \
  --env draft \
  --kind key_value \
  --type team

echo ""
echo "Configuring fraud-api-config connection for live environment..."
orchestrate connections configure \
  --app-id "$APP_ID" \
  --env live \
  --kind key_value \
  --type team

echo ""
echo "Setting fraud API credentials for draft environment..."
orchestrate connections set-credentials \
  --app-id "$APP_ID" \
  --env draft \
  -e "FRAUD_API_URL=$API_URL"

echo ""
echo "Setting fraud API credentials for live environment..."
orchestrate connections set-credentials \
  --app-id "$APP_ID" \
  --env live \
  -e "FRAUD_API_URL=$API_URL"

echo ""
echo "✅ Connection 'fraud-api-config' configured successfully"
echo ""
echo "=========================================="
echo "✅ Fraud API connection setup complete!"
echo "=========================================="
echo ""
echo "Connection details:"
echo "  - Connection ID: fraud-api-config"
echo "  - Type: Key-Value"
echo "  - FRAUD_API_URL: $API_URL"
echo ""
echo "Next steps:"
echo "  - Import tools: ./import_tools.sh"
echo "  - Verify connection: orchestrate connections list"
echo ""
echo "Note: When ngrok restarts, run this script again to update the URL"
echo "      or update the connection manually in watsonx Orchestrate"
echo ""

# Made with Bob