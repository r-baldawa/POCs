#!/bin/bash

# teardown_agents.sh
# Remove imported agents from the active watsonx Orchestrate environment

set -euo pipefail

echo "=========================================="
echo "  watsonx Orchestrate Agent Teardown"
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

echo "Removing agents in reverse dependency order..."
echo "  1. transaction_research_agent"
echo "  2. remedial_action_agent"
echo "  3. fraud_soft_agent"
echo "  4. fraud_hard_agent"
echo ""

remove_agent() {
    local agent_name="$1"

    echo "→ Removing $agent_name"
    orchestrate agents remove --name "$agent_name" --kind native || echo "⚠️  Skipped $agent_name (not found or already removed)"
    echo ""
}

remove_agent "transaction_research_agent"
remove_agent "remedial_action_agent"
remove_agent "fraud_soft_agent"
remove_agent "fraud_hard_agent"

echo "=========================================="
echo "✅ Agent teardown complete!"
echo "=========================================="
echo ""
echo "Removed agent names:"
echo "  - transaction_research_agent"
echo "  - remedial_action_agent"
echo "  - fraud_soft_agent"
echo "  - fraud_hard_agent"
echo ""
echo "Tip: run 'orchestrate agents list' to verify removal."

# Made with Bob
