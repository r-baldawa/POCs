#!/bin/bash

# Start the Credit Fraud Detection API Server
# This script starts the FastAPI server and optionally sets up ngrok tunnel

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "=========================================="
echo "Credit Fraud Detection API Server Startup"
echo "=========================================="
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Error: python3 not found${NC}"
    echo "Please install Python 3.9 or higher"
    exit 1
fi

echo -e "${GREEN}✓ Python found${NC}"

# Check if virtual environment exists at project root, create if not
PROJECT_ROOT="${SCRIPT_DIR}/.."
if [ ! -d "${PROJECT_ROOT}/venv" ]; then
    echo ""
    echo "Creating virtual environment at project root..."
    python3 -m venv "${PROJECT_ROOT}/venv"
    echo -e "${GREEN}✓ Virtual environment created${NC}"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source "${PROJECT_ROOT}/venv/bin/activate"
echo -e "${GREEN}✓ Virtual environment activated${NC}"

# Install requirements
echo ""
echo "Installing/updating requirements..."
pip install -q --upgrade pip
pip install -q -r "${PROJECT_ROOT}/requirements.txt"
echo -e "${GREEN}✓ Requirements installed${NC}"

# Initialize storage files if they don't exist
if [ ! -f "${SCRIPT_DIR}/../transactions/users.json" ]; then
    echo ""
    echo "Initializing users.json..."
    echo '{}' > "${SCRIPT_DIR}/../transactions/users.json"
    echo -e "${GREEN}✓ users.json created${NC}"
fi

if [ ! -f "${SCRIPT_DIR}/../transactions/transactions.json" ]; then
    echo ""
    echo "Initializing transactions.json..."
    echo '{}' > "${SCRIPT_DIR}/../transactions/transactions.json"
    echo -e "${GREEN}✓ transactions.json created${NC}"
fi

# Check if ngrok is available
NGROK_AVAILABLE=false
if command -v ngrok &> /dev/null; then
    NGROK_AVAILABLE=true
    echo -e "${GREEN}✓ ngrok found${NC}"
else
    echo -e "${YELLOW}⚠ ngrok not found (optional)${NC}"
    echo "  Install ngrok from https://ngrok.com/ to expose the API publicly"
fi

echo ""
echo "=========================================="
echo "Starting FastAPI Server"
echo "=========================================="
echo ""
echo -e "${BLUE}Server will run on: http://localhost:8001${NC}"
echo -e "${BLUE}API docs available at: http://localhost:8001/docs${NC}"
echo ""

# Start the server in the background
cd "${SCRIPT_DIR}/../transactions"
python3 -m uvicorn api_server:app --host 0.0.0.0 --port 8001 &
SERVER_PID=$!

# Wait for server to start
echo "Waiting for server to start..."
sleep 3

# Check if server is running
if ps -p $SERVER_PID > /dev/null; then
    echo -e "${GREEN}✓ Server started successfully (PID: $SERVER_PID)${NC}"
else
    echo -e "${RED}✗ Server failed to start${NC}"
    exit 1
fi

# Test the server
echo ""
echo "Testing server..."
if curl -s http://localhost:8001/ > /dev/null; then
    echo -e "${GREEN}✓ Server is responding${NC}"
else
    echo -e "${RED}✗ Server is not responding${NC}"
    kill $SERVER_PID 2>/dev/null
    exit 1
fi

echo ""
echo "=========================================="

# Ask if user wants to set up ngrok
if [ "$NGROK_AVAILABLE" = true ]; then
    echo ""
    
    # Check if running in AUTO_MODE (non-interactive)
    if [ "${AUTO_MODE:-false}" = "true" ]; then
        echo "AUTO_MODE detected - automatically setting up ngrok..."
        REPLY="y"
    else
        read -p "Do you want to expose the API via ngrok? (y/n): " -n 1 -r
        echo ""
    fi
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        echo "Starting ngrok tunnel..."
        ngrok http 8001 > /dev/null &
        NGROK_PID=$!
        
        # Wait for ngrok to start
        sleep 3
        
        # Get ngrok URL
        NGROK_URL=$(curl -s http://localhost:4040/api/tunnels | grep -o '"public_url":"https://[^"]*' | grep -o 'https://[^"]*' | head -1)
        
        if [ -n "$NGROK_URL" ]; then
            echo -e "${GREEN}✓ ngrok tunnel established${NC}"
            echo ""
            echo "=========================================="
            echo -e "${BLUE}Public URL: ${NGROK_URL}${NC}"
            echo "=========================================="
            echo ""
            echo "Set this environment variable before importing tools:"
            echo -e "${YELLOW}export FRAUD_API_URL=${NGROK_URL}${NC}"
            echo ""
            echo "Or update your agent configuration to use this URL."
            echo ""
            
            # Save to .env file (update or append FRAUD_API_URL)
            if [ -f "${SCRIPT_DIR}/.env" ]; then
                # File exists - update FRAUD_API_URL if present, otherwise append
                if grep -q "^FRAUD_API_URL=" "${SCRIPT_DIR}/.env"; then
                    # Update existing line
                    sed -i.bak "s|^FRAUD_API_URL=.*|FRAUD_API_URL=${NGROK_URL}|" "${SCRIPT_DIR}/.env"
                    rm -f "${SCRIPT_DIR}/.env.bak"
                else
                    # Append new line
                    echo "FRAUD_API_URL=${NGROK_URL}" >> "${SCRIPT_DIR}/.env"
                fi
            else
                # File doesn't exist - create it
                echo "FRAUD_API_URL=${NGROK_URL}" > "${SCRIPT_DIR}/.env"
            fi
            echo -e "${GREEN}✓ Saved to .env file${NC}"
        else
            echo -e "${RED}✗ Failed to get ngrok URL${NC}"
            kill $NGROK_PID 2>/dev/null
        fi
    fi
fi

echo ""
echo "=========================================="
echo "Server is running!"
echo "=========================================="
echo ""
echo "Server PID: $SERVER_PID"
echo "Local URL: http://localhost:8001"
echo "API Docs: http://localhost:8001/docs"
echo ""
echo "To stop the server:"
echo "  kill $SERVER_PID"
if [ -n "$NGROK_PID" ]; then
    echo "  kill $NGROK_PID  (to stop ngrok)"
fi
echo ""
echo "Or press Ctrl+C to stop all services"
echo ""

# Save PIDs to file for easy cleanup
echo "$SERVER_PID" > "${SCRIPT_DIR}/.server.pid"
if [ -n "$NGROK_PID" ]; then
    echo "$NGROK_PID" > "${SCRIPT_DIR}/.ngrok.pid"
fi

# Wait for user interrupt
trap "echo ''; echo 'Stopping services...'; kill $SERVER_PID 2>/dev/null; [ -n '$NGROK_PID' ] && kill $NGROK_PID 2>/dev/null; echo 'Services stopped'; exit 0" INT

# Keep script running
wait $SERVER_PID

# Made with Bob