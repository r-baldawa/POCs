#!/bin/bash

# setup_servicenow.sh
# Script to configure ServiceNow credentials in watsonx Orchestrate using the ADK

set -e

echo "=== ServiceNow Credentials Setup for watsonx Orchestrate ==="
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

# Prompt for ServiceNow credentials (use env values as defaults if available)
if [ -z "$SERVICENOW_URL" ]; then
    read -p "Enter your ServiceNow Instance URL (e.g., https://dev12345.service-now.com): " SERVICENOW_URL
    export SERVICENOW_URL
else
    echo "Using ServiceNow URL from .env: $SERVICENOW_URL"
fi

if [ -z "$SERVICENOW_USERNAME" ]; then
    read -p "Enter your ServiceNow Username: " SERVICENOW_USERNAME
else
    echo "Using ServiceNow Username from .env: $SERVICENOW_USERNAME"
fi

if [ -z "$SERVICENOW_PASSWORD" ]; then
    read -sp "Enter your ServiceNow Password: " SERVICENOW_PASSWORD
    echo ""
else
    echo "Using ServiceNow Password from .env: ********"
fi

APP_ID="service-now"
YAML_CONFIG="$SCRIPT_DIR/servicenow_connection.yaml"

# Create a temporary YAML file with environment variables substituted
TEMP_YAML=$(mktemp "${TMPDIR:-/tmp}/servicenow_connection.XXXXXX.yaml")
trap "rm -f $TEMP_YAML" EXIT

echo ""
echo "Creating ServiceNow connection configuration..."
# Substitute environment variables in YAML
envsubst < "$YAML_CONFIG" > "$TEMP_YAML"

echo ""
echo "Importing ServiceNow connection from YAML configuration..."
orchestrate connections import --file "$TEMP_YAML"

echo ""
echo "Setting ServiceNow credentials for draft environment..."
orchestrate connections set-credentials \
  --app-id "$APP_ID" \
  --env draft \
  --username "$SERVICENOW_USERNAME" \
  --password "$SERVICENOW_PASSWORD"

echo ""
echo "Setting ServiceNow credentials for live environment..."
orchestrate connections set-credentials \
  --app-id "$APP_ID" \
  --env live \
  --username "$SERVICENOW_USERNAME" \
  --password "$SERVICENOW_PASSWORD"

echo ""
echo "✅ ServiceNow credentials configured successfully!"
echo ""

# Made with Bob