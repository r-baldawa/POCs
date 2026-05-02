#!/bin/bash

# Fraud Detection Agent Deployment Script
# This script automates the import of tools and agent to watsonx Orchestrate

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Banner
echo ""
echo "=========================================="
echo "  Fraud Detection Agent Deployment"
echo "=========================================="
echo ""

# Check if orchestrate CLI is installed
print_info "Checking for orchestrate CLI..."
if ! command_exists orchestrate; then
    print_error "orchestrate CLI not found!"
    echo "Please install the IBM watsonx Orchestrate ADK first:"
    echo "  pip install ibm-watsonx-orchestrate"
    exit 1
fi
print_success "orchestrate CLI found"

# Check if .env file exists
print_info "Checking for .env file..."
if [ ! -f ".env" ]; then
    print_warning ".env file not found"
    echo "Please create a .env file with your credentials."
    echo "You can copy .env.example and fill in your values:"
    echo "  cp .env.example .env"
    echo ""
    read -p "Do you want to continue without .env? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    print_success ".env file found"
fi

# Check if tools directory exists
print_info "Checking for tools directory..."
if [ ! -d "tools" ]; then
    print_error "tools directory not found!"
    exit 1
fi
print_success "tools directory found"

# Check if agent YAML exists
print_info "Checking for agent configuration..."
if [ ! -f "fraud_detection_agent.yaml" ]; then
    print_error "fraud_detection_agent.yaml not found!"
    exit 1
fi
print_success "Agent configuration found"

echo ""
echo "=========================================="
echo "  Step 1: Importing Tools"
echo "=========================================="
echo ""

# Import get_user_transactions tool
print_info "Importing get_user_transactions tool..."
if orchestrate tools import -k python -f tools/get_user_transactions.py; then
    print_success "get_user_transactions tool imported successfully"
else
    print_error "Failed to import get_user_transactions tool"
    exit 1
fi

echo ""

# Import get_risk_scores tool
print_info "Importing get_risk_scores tool..."
if orchestrate tools import -k python -f tools/get_risk_scores.py; then
    print_success "get_risk_scores tool imported successfully"
else
    print_error "Failed to import get_risk_scores tool"
    exit 1
fi

echo ""
echo "=========================================="
echo "  Step 2: Importing Agent"
echo "=========================================="
echo ""

# Import agent
print_info "Importing fraud_detection_agent..."
if orchestrate agents import -f fraud_detection_agent.yaml; then
    print_success "fraud_detection_agent imported successfully"
else
    print_error "Failed to import fraud_detection_agent"
    exit 1
fi

echo ""
echo "=========================================="
echo "  Step 3: Verification"
echo "=========================================="
echo ""

# List imported tools
print_info "Listing imported tools..."
echo ""
orchestrate tools list | grep -E "(get_user_transactions|get_risk_scores)" || print_warning "Tools not found in list"

echo ""

# List imported agents
print_info "Listing imported agents..."
echo ""
orchestrate agents list | grep "fraud_detection_agent" || print_warning "Agent not found in list"

echo ""
echo "=========================================="
echo "  Deployment Complete!"
echo "=========================================="
echo ""
print_success "All components deployed successfully!"
echo ""
echo "Next steps:"
echo "  1. Start the chat interface:"
echo "     ${GREEN}orchestrate chat start${NC}"
echo ""
echo "  2. Test the agent with a sample query:"
echo "     ${BLUE}Analyze this transaction:${NC}"
echo "     ${BLUE}- User ID: user_12345${NC}"
echo "     ${BLUE}- Amount: \$2,500${NC}"
echo "     ${BLUE}- Country: RU${NC}"
echo "     ${BLUE}- MCC: 7995${NC}"
echo "     ${BLUE}- Merchant: Online Casino${NC}"
echo ""
echo "  3. View agent details:"
echo "     ${GREEN}orchestrate agents get fraud_detection_agent${NC}"
echo ""
echo "  4. View tool details:"
echo "     ${GREEN}orchestrate tools get get_user_transactions${NC}"
echo "     ${GREEN}orchestrate tools get get_risk_scores${NC}"
echo ""

# Made with Bob
