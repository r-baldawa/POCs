#!/bin/bash

# setup_gmail.sh
# Script to configure Gmail credentials in watsonx Orchestrate using the ADK

set -e

echo "=== Gmail Credentials Setup for watsonx Orchestrate ==="
echo ""

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Source .env file if it exists
if [ -f "$SCRIPT_DIR/.env" ]; then
    echo "Loading environment variables from .env file..."
    set -a
    source "$SCRIPT_DIR/.env"
    set +a
    echo ""
fi

# Prompt for Gmail credentials (use env values as defaults if available)
if [ -z "$GMAIL_USER" ]; then
    read -p "Enter your Gmail email address: " GMAIL_USER
else
    echo "Using Gmail email from .env: $GMAIL_USER"
fi

if [ -z "$GMAIL_APP_PASSWORD" ]; then
    read -sp "Enter your Gmail App Password: " GMAIL_APP_PASSWORD
    echo ""
else
    echo "Using Gmail App Password from .env: ********"
fi

APP_ID="gmail-credentials"

echo ""
echo "Adding Gmail connection..."
orchestrate connections add --app-id "$APP_ID" 2>/dev/null || echo "Connection already exists, continuing..."

echo ""
echo "Configuring Gmail connection for draft environment..."
orchestrate connections configure \
  --app-id "$APP_ID" \
  --env draft \
  --kind key_value \
  --type team

echo ""
echo "Configuring Gmail connection for live environment..."
orchestrate connections configure \
  --app-id "$APP_ID" \
  --env live \
  --kind key_value \
  --type team

echo ""
echo "Setting Gmail credentials for draft environment..."
orchestrate connections set-credentials \
  --app-id "$APP_ID" \
  --env draft \
  -e "GMAIL_USER=$GMAIL_USER" \
  -e "GMAIL_APP_PASSWORD=$GMAIL_APP_PASSWORD"

echo ""
echo "Setting Gmail credentials for live environment..."
orchestrate connections set-credentials \
  --app-id "$APP_ID" \
  --env live \
  -e "GMAIL_USER=$GMAIL_USER" \
  -e "GMAIL_APP_PASSWORD=$GMAIL_APP_PASSWORD"

echo ""
echo "✅ Gmail credentials configured successfully!"
echo ""

# Made with Bob