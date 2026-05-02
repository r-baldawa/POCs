#!/bin/bash

# import_agents.sh
# Import native agents into watsonx Orchestrate using the active ADK environment

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
AGENTS_DIR="$PROJECT_ROOT/agents"

echo "=========================================="
echo "  watsonx Orchestrate Agent Import"
echo "=========================================="
echo ""

if ! command -v orchestrate &> /dev/null; then
    echo "❌ Error: 'orchestrate' command not found."
    echo "Run ./scripts/setup_environment.sh first."
    exit 1
fi

if [ ! -d "$AGENTS_DIR" ]; then
    echo "❌ Error: agents directory not found at $AGENTS_DIR"
    exit 1
fi

echo "Using agents directory: $AGENTS_DIR"
echo ""

echo "Checking active watsonx Orchestrate environment..."
ACTIVE_ENV="$(orchestrate env list 2>&1 | grep -E "\(active\)" || true)"
if [ -z "$ACTIVE_ENV" ]; then
    echo "⚠️  No active environment detected."
    echo ""
    echo "Available environments:"
    orchestrate env list || echo "  (none found)"
    echo ""
    echo "To fix this:"
    echo "  1. Run: ./scripts/setup_environment.sh"
    echo "  2. Or activate an existing environment: orchestrate env activate <env-name>"
    echo ""
    exit 1
fi
echo "✅ Active environment: $ACTIVE_ENV"
echo ""

echo "Important import order:"
echo "  1. fraud_hard_agent"
echo "  2. fraud_soft_agent"
echo "  3. remedial_action_agent"
echo "  4. transaction_research_agent"
echo ""
echo "The transaction_research agent calls the Remedial Action Agent,"
echo "and the Remedial Action Agent references the hard and soft agents, so they must exist first."
echo ""

import_agent() {
    local agent_file="$1"

    echo "→ Importing $(basename "$agent_file")"
    orchestrate agents import -f "$agent_file"
    echo "✅ Imported $(basename "$agent_file")"
    echo ""
}

import_agent "$AGENTS_DIR/hard_agent.yaml"
import_agent "$AGENTS_DIR/soft_agent.yaml"
import_agent "$AGENTS_DIR/remedial_action_agent.yaml"
import_agent "$AGENTS_DIR/transaction_research.yaml"

echo "=========================================="
echo "✅ Agent import complete!"
echo "=========================================="
echo ""
echo "Imported files:"
echo "  - hard_agent.yaml"
echo "  - soft_agent.yaml"
echo "  - remedial_action_agent.yaml"
echo "  - transaction_research.yaml"
echo ""
echo "Tip: run 'orchestrate agents list' to verify the imported agents."

# Made with Bob
