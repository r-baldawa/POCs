#!/bin/bash

# Stop the Confluent testcase ingestor UI.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${SCRIPT_DIR}/.confluent_ingestor.pid"

GREEN='\033[0;32m'
NC='\033[0m'

echo "Stopping Confluent testcase ingestor UI..."

if [ -f "$PID_FILE" ]; then
    INGESTOR_PID="$(cat "$PID_FILE")"
    if ps -p "$INGESTOR_PID" > /dev/null 2>&1; then
        kill "$INGESTOR_PID"
        echo -e "${GREEN}✓ Confluent ingestor UI stopped (PID: ${INGESTOR_PID})${NC}"
    else
        echo "Confluent ingestor UI is not running"
    fi
    rm -f "$PID_FILE"
else
    echo "No Confluent ingestor PID file found"
fi

echo "Done"
