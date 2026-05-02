#!/bin/bash

# import_tools.sh
# Import Python tools into watsonx Orchestrate using the active ADK environment

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TOOLS_DIR="$PROJECT_ROOT/tools"
REQUIREMENTS_FILE="$PROJECT_ROOT/requirements.txt"

echo "=========================================="
echo "  watsonx Orchestrate Tool Import"
echo "=========================================="
echo ""

if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' command not found."
    echo "Run ./scripts/setup_environment.sh first."
    exit 1
fi

if [ ! -d "$TOOLS_DIR" ]; then
    echo "❌ Error: tools directory not found at $TOOLS_DIR"
    exit 1
fi

if [ ! -f "$REQUIREMENTS_FILE" ]; then
    echo "❌ Error: requirements file not found at $REQUIREMENTS_FILE"
    exit 1
fi

echo "Using tools directory: $TOOLS_DIR"
echo "Using requirements file: $REQUIREMENTS_FILE"
echo ""

echo "Checking active watsonx Orchestrate environment..."
ACTIVE_ENV="$(orchestrate env list 2>&1 | grep -i "active" || true)"
if [ -z "$ACTIVE_ENV" ]; then
    echo "⚠️  No active environment detected."
    echo "Activate one with 'orchestrate env activate <env>' or run ./scripts/setup_environment.sh."
    exit 1
fi
echo "✅ $ACTIVE_ENV"
echo ""

echo "Importing Python tools..."
echo ""

import_tool() {
    local tool_file="$1"
    shift
    local extra_args=("$@")

    echo "→ Importing $(basename "$tool_file")"
    if [ ${#extra_args[@]} -gt 0 ]; then
        orchestrate tools import \
            -k python \
            -f "$tool_file" \
            -r "$REQUIREMENTS_FILE" \
            "${extra_args[@]}"
    else
        orchestrate tools import \
            -k python \
            -f "$tool_file" \
            -r "$REQUIREMENTS_FILE"
    fi
    echo "✅ Imported $(basename "$tool_file")"
    echo ""
}

import_tool "$TOOLS_DIR/fraud_tools.py" -a fraud-api-config
import_tool "$TOOLS_DIR/freeze_card.py"
import_tool "$TOOLS_DIR/send_banking_app_notification.py"
import_tool "$TOOLS_DIR/send_email_alert.py" -a gmail-credentials
import_tool "$TOOLS_DIR/raise_servicenow_request.py" -a service-now

echo "=========================================="
echo "✅ Tool import complete!"
echo "=========================================="
echo ""
echo "Imported files:"
echo "  - fraud_tools.py (bound to app id: fraud-api-config)"
echo "  - freeze_card.py"
echo "  - send_banking_app_notification.py"
echo "  - send_email_alert.py (bound to app id: gmail-credentials)"
echo "  - raise_servicenow_request.py (bound to app id: service-now)"
echo ""
echo "Tip: run 'orchestrate tools list' to verify the imported tools."

# Made with Bob
