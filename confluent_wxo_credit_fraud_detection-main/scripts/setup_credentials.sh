#!/bin/bash

# setup_credentials.sh
# Combined script to configure both Gmail and ServiceNow credentials in watsonx Orchestrate

set -e

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================="
echo "  Credentials Setup for watsonx Orchestrate"
echo "=========================================="
echo ""
echo "This script will configure credentials for:"
echo "  1. Gmail"
echo "  2. ServiceNow"
echo ""
echo "Make sure you have the watsonx Orchestrate ADK installed."
echo ""

# Source .env file if it exists
if [ -f "$SCRIPT_DIR/.env" ]; then
    echo "📄 Found .env file - credentials will be loaded from it if available"
    echo ""
fi

# Check if orchestrate CLI is available
if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' command not found."
    echo "Please install the watsonx Orchestrate ADK first."
    exit 1
fi

echo "✅ watsonx Orchestrate ADK detected"
echo ""

# Prompt user for which services to configure
echo "Which credentials would you like to configure?"
echo "  1) Gmail only"
echo "  2) ServiceNow only"
echo "  3) Both Gmail and ServiceNow"
read -p "Enter your choice (1-3): " CHOICE
echo ""

case $CHOICE in
    1)
        echo "Configuring Gmail credentials..."
        "$SCRIPT_DIR/setup_gmail.sh"
        ;;
    2)
        echo "Configuring ServiceNow credentials..."
        "$SCRIPT_DIR/setup_servicenow.sh"
        ;;
    3)
        echo "Configuring both Gmail and ServiceNow credentials..."
        echo ""
        "$SCRIPT_DIR/setup_gmail.sh"
        echo ""
        echo "=========================================="
        echo ""
        "$SCRIPT_DIR/setup_servicenow.sh"
        ;;
    *)
        echo "❌ Invalid choice. Please run the script again and select 1, 2, or 3."
        exit 1
        ;;
esac

echo ""
echo "=========================================="
echo "✅ Credential setup complete!"
echo "=========================================="
echo ""

# Made with Bob