#!/bin/bash

# teardown_tools.sh
# Remove imported tools from the active watsonx Orchestrate environment

set -euo pipefail

TOOLS=(
  "check_watchlist"
  "get_user_history"
  "log_outcome"
  "freeze_card"
  "send_banking_app_notification"
  "send_email_alert"
  "raise_servicenow_request"
)

echo "=========================================="
echo "  watsonx Orchestrate Tool Teardown"
echo "=========================================="
echo ""

if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' command not found."
    echo "Run ./scripts/setup_environment.sh first."
    exit 1
fi

echo "Checking active watsonx Orchestrate environment..."
ACTIVE_ENV="$(orchestrate env list 2>&1 | grep -i "active" || true)"
if [ -z "$ACTIVE_ENV" ]; then
    echo "⚠️  No active environment detected."
    echo "Activate one with 'orchestrate env activate <env>' or run ./scripts/setup_environment.sh."
    exit 1
fi
echo "✅ $ACTIVE_ENV"
echo ""

echo "Removing tools from the active environment..."
echo ""

for tool_name in "${TOOLS[@]}"; do
    echo "→ Removing $tool_name"
    orchestrate tools remove -n "$tool_name" || echo "⚠️  Skipped $tool_name (not found or already removed)"
    echo ""
done

echo "=========================================="
echo "✅ Tool teardown complete!"
echo "=========================================="
echo ""
echo "Removed tool names:"
echo "  - check_watchlist"
echo "  - get_user_history"
echo "  - log_outcome"
echo "  - freeze_card"
echo "  - send_banking_app_notification"
echo "  - send_email_alert"
echo "  - raise_servicenow_request"
echo ""
echo "Tip: run 'orchestrate tools list' to verify removal."

# Made with Bob
