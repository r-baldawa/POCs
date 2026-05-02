#!/bin/bash

# teardown_credentials.sh
# Script to remove Gmail and ServiceNow connections from watsonx Orchestrate

set -euo pipefail

echo "=========================================="
echo "  Credentials Teardown for watsonx Orchestrate"
echo "=========================================="
echo ""
echo "This script will remove connections for:"
echo "  1. Gmail"
echo "  2. ServiceNow"
echo ""

# Check if orchestrate CLI is available
if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' command not found."
    echo "Please install the watsonx Orchestrate ADK first."
    exit 1
fi

echo "✅ watsonx Orchestrate ADK detected"
echo ""

remove_connection() {
    local app_id="$1"
    local label="$2"
    local output=""
    local status=0

    echo "Removing $label connection..."
    set +e
    output="$(orchestrate connections remove --app-id "$app_id" 2>&1)"
    status=$?
    set -e

    if [ $status -eq 0 ]; then
        echo "$output"
        echo "✅ $label connection removed successfully!"
    elif [[ "$output" == *"not found"* ]] || [[ "$output" == *"Application $app_id not found"* ]]; then
        echo "$output"
        echo "ℹ️  $label connection was already absent."
    else
        echo "$output"
        echo "⚠️  Failed to remove $label connection."
    fi
    echo ""
}

# Prompt user for which services to remove
echo "Which connections would you like to remove?"
echo "  1) Gmail only"
echo "  2) ServiceNow only"
echo "  3) Both Gmail and ServiceNow"
echo "  4) Cancel"
read -r -p "Enter your choice (1-4): " CHOICE
echo ""

case $CHOICE in
    1)
        remove_connection "gmail-credentials" "Gmail"
        ;;
    2)
        remove_connection "service-now" "ServiceNow"
        ;;
    3)
        echo "Removing both Gmail and ServiceNow connections..."
        echo ""
        remove_connection "gmail-credentials" "Gmail"
        remove_connection "service-now" "ServiceNow"
        ;;
    4)
        echo "Teardown cancelled."
        exit 0
        ;;
    *)
        echo "❌ Invalid choice. Please run the script again and select 1, 2, 3, or 4."
        exit 1
        ;;
esac

echo ""
echo "=========================================="
echo "✅ Credential teardown complete!"
echo "=========================================="
echo ""

# Made with Bob