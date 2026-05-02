#!/bin/bash

# teardown_fraud_api.sh
# Script to remove the fraud API connection from watsonx Orchestrate

set -e

echo "=========================================="
echo "  Fraud API Connection Teardown"
echo "=========================================="
echo ""

# Check if orchestrate CLI is installed
if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' CLI not found."
    echo "Please install watsonx Orchestrate ADK first."
    exit 1
fi

# Check if connection exists
echo "Checking for fraud-api-config connection..."
EXISTING_CONN=$(orchestrate connections list 2>&1 | grep "fraud-api-config" || echo "")

if [[ -z "$EXISTING_CONN" ]]; then
    echo "⚠️  Connection 'fraud-api-config' not found"
    echo "Nothing to remove"
    exit 0
fi

echo "Found connection 'fraud-api-config'"
echo ""
read -p "Are you sure you want to delete this connection? (y/n): " CONFIRM

if [[ ! $CONFIRM =~ ^[Yy]$ ]]; then
    echo "Teardown cancelled"
    exit 0
fi

echo ""
echo "Removing fraud-api-config connection..."
orchestrate connections remove --app-id fraud-api-config

echo ""
echo "✅ Connection 'fraud-api-config' removed successfully"
echo ""
echo "=========================================="
echo "✅ Fraud API connection teardown complete!"
echo "=========================================="
echo ""

# Made with Bob