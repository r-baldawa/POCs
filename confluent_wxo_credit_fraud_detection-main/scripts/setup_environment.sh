#!/bin/bash

# setup_environment.sh
# Script to install watsonx Orchestrate ADK and configure environment

set -e

echo "=========================================="
echo "  watsonx Orchestrate Environment Setup"
echo "=========================================="
echo ""

# Check if pip or pip3 is available
PIP_CMD=""
if command -v pip3 &> /dev/null; then
    PIP_CMD="pip3"
    echo "✅ pip3 detected"
elif command -v pip &> /dev/null; then
    PIP_CMD="pip"
    echo "✅ pip detected"
else
    echo "❌ Error: Neither 'pip' nor 'pip3' command found."
    echo "Please install Python and pip first."
    exit 1
fi
echo ""

# Check if orchestrate CLI is already installed
if command -v orchestrate &> /dev/null; then
    echo "✅ watsonx Orchestrate ADK is already installed"
    ORCHESTRATE_VERSION=$(orchestrate --version 2>&1 || echo "unknown")
    echo "   Version: $ORCHESTRATE_VERSION"
    echo ""
    read -p "Do you want to reinstall/upgrade the ADK? (y/n): " REINSTALL
    if [[ $REINSTALL =~ ^[Yy]$ ]]; then
        echo ""
        echo "Upgrading watsonx Orchestrate ADK..."
        $PIP_CMD install --upgrade ibm-watsonx-orchestrate
        echo "✅ ADK upgraded successfully"
    fi
else
    echo "Installing watsonx Orchestrate ADK..."
    $PIP_CMD install ibm-watsonx-orchestrate
    echo "✅ ADK installed successfully"
fi

echo ""
echo "=========================================="
echo "  Environment Configuration"
echo "=========================================="
echo ""

# Check if environment already exists
echo "Checking for existing environments..."
EXISTING_ENVS=$(orchestrate env list 2>&1 || echo "")

if [[ -n "$EXISTING_ENVS" ]] && [[ "$EXISTING_ENVS" != *"No environments"* ]]; then
    echo ""
    echo "Existing environments:"
    echo "$EXISTING_ENVS"
    echo ""
    read -p "Do you want to add a new environment? (y/n): " ADD_NEW
    if [[ ! $ADD_NEW =~ ^[Yy]$ ]]; then
        echo ""
        read -p "Enter the name of the environment to activate: " ENV_NAME
        orchestrate env activate "$ENV_NAME"
        echo "✅ Environment '$ENV_NAME' activated"
        echo ""
        echo "=========================================="
        echo "✅ Environment setup complete!"
        echo "=========================================="
        echo ""
        exit 0
    fi
fi

echo ""
echo "Adding new watsonx Orchestrate environment..."
echo ""

# Prompt for environment details
read -p "Enter environment name (e.g., my-wxo-env): " ENV_NAME
read -p "Enter service instance URL (e.g., https://your-instance.watsonx.ibm.com): " SERVICE_URL

echo ""
echo "Adding environment '$ENV_NAME'..."
orchestrate env add -n "$ENV_NAME" -u "$SERVICE_URL" --activate

echo ""
echo "✅ Environment '$ENV_NAME' added and activated"
echo ""

# Verify the active environment
echo "Verifying active environment..."
ACTIVE_ENV=$(orchestrate env list 2>&1 | grep -i "active" || echo "")
if [[ -n "$ACTIVE_ENV" ]]; then
    echo "✅ Active environment: $ACTIVE_ENV"
else
    echo "⚠️  Could not verify active environment. Please check with 'orchestrate env list'"
fi

echo ""
echo "=========================================="
echo "✅ Environment setup complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "  1. Run './setup_credentials.sh' to configure Gmail and ServiceNow credentials"
echo "  2. Or run './setup_gmail.sh' or './setup_servicenow.sh' individually"
echo ""

# Made with Bob