#!/bin/bash

# Start the Confluent testcase ingestor UI in the background.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
CONFLUENT_DIR="${PROJECT_ROOT}/confluent"
PID_FILE="${SCRIPT_DIR}/.confluent_ingestor.pid"
LOG_FILE="${SCRIPT_DIR}/confluent_ingestor.log"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo "=========================================="
echo "Confluent Testcase Ingestor Startup"
echo "=========================================="
echo ""

if [ -f "$PID_FILE" ]; then
    EXISTING_PID="$(cat "$PID_FILE")"
    if ps -p "$EXISTING_PID" > /dev/null 2>&1; then
        echo -e "${YELLOW}⚠ Confluent ingestor UI is already running (PID: ${EXISTING_PID})${NC}"
        echo -e "${BLUE}URL: http://${FRAUD_INGEST_UI_HOST:-127.0.0.1}:${FRAUD_INGEST_UI_PORT:-8765}${NC}"
        exit 0
    fi
    rm -f "$PID_FILE"
fi

if [ -f "${SCRIPT_DIR}/.env" ]; then
    echo "Loading environment variables from scripts/.env..."
    set -a
    source "${SCRIPT_DIR}/.env"
    set +a
    echo -e "${GREEN}✓ Environment variables loaded${NC}"
fi

REQUIRED_VARS=(
    KAFKA_BOOTSTRAP_SERVERS
    KAFKA_API_KEY
    KAFKA_API_SECRET
    WXO_API_KEY
    WXO_BASE_URL
    FRAUD_BRAIN_AGENT_ID
    FRAUD_NOTIFICATION_EMAIL
)

MISSING=()
for VAR_NAME in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!VAR_NAME:-}" ]; then
        MISSING+=("$VAR_NAME")
    fi
done

if [ "${#MISSING[@]}" -gt 0 ]; then
    echo -e "${RED}✗ Missing required Confluent ingestor variables:${NC}"
    printf '  - %s\n' "${MISSING[@]}"
    echo ""
    echo "Add them to scripts/.env, then rerun:"
    echo "  cd scripts && ./start_confluent_ingestor.sh"
    exit 1
fi

if [ ! -d "${PROJECT_ROOT}/venv" ]; then
    echo "Creating virtual environment at project root..."
    python3 -m venv "${PROJECT_ROOT}/venv"
    echo -e "${GREEN}✓ Virtual environment created${NC}"
fi

echo "Activating virtual environment..."
source "${PROJECT_ROOT}/venv/bin/activate"
echo -e "${GREEN}✓ Virtual environment activated${NC}"

echo "Installing/updating requirements..."
pip install -q --upgrade pip
pip install -q -r "${PROJECT_ROOT}/requirements.txt"
echo -e "${GREEN}✓ Requirements installed${NC}"

HOST="${FRAUD_INGEST_UI_HOST:-127.0.0.1}"
PORT="${FRAUD_INGEST_UI_PORT:-8765}"

echo ""
echo "Starting Confluent testcase ingestor UI..."
cd "$CONFLUENT_DIR"
python3 fraud_demo_ui.py > "$LOG_FILE" 2>&1 &
INGESTOR_PID=$!

sleep 2
if ps -p "$INGESTOR_PID" > /dev/null 2>&1; then
    echo "$INGESTOR_PID" > "$PID_FILE"
    echo -e "${GREEN}✓ Confluent ingestor UI started (PID: ${INGESTOR_PID})${NC}"
    echo -e "${BLUE}URL: http://${HOST}:${PORT}${NC}"
    echo "Log file: $LOG_FILE"
else
    echo -e "${RED}✗ Confluent ingestor UI failed to start${NC}"
    echo "Check log file: $LOG_FILE"
    exit 1
fi

