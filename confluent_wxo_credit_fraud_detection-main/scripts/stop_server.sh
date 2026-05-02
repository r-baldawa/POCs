#!/bin/bash

# Stop the Credit Fraud Detection API Server and ngrok

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

echo "Stopping Credit Fraud Detection API Server..."

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Stop server
if [ -f "${SCRIPT_DIR}/.server.pid" ]; then
    SERVER_PID=$(cat "${SCRIPT_DIR}/.server.pid")
    if ps -p $SERVER_PID > /dev/null 2>&1; then
        kill $SERVER_PID
        echo -e "${GREEN}✓ Server stopped (PID: $SERVER_PID)${NC}"
    else
        echo "Server not running"
    fi
    rm "${SCRIPT_DIR}/.server.pid"
else
    echo "No server PID file found"
fi

# Stop ngrok
if [ -f "${SCRIPT_DIR}/.ngrok.pid" ]; then
    NGROK_PID=$(cat "${SCRIPT_DIR}/.ngrok.pid")
    if ps -p $NGROK_PID > /dev/null 2>&1; then
        kill $NGROK_PID
        echo -e "${GREEN}✓ ngrok stopped (PID: $NGROK_PID)${NC}"
    else
        echo "ngrok not running"
    fi
    rm "${SCRIPT_DIR}/.ngrok.pid"
fi

echo "Done"

# Made with Bob