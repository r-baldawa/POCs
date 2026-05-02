#!/bin/bash

# teardown_data.sh
# Wipe local API data files for users and transactions

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
USERS_FILE="$PROJECT_ROOT/transactions/users.json"
TRANSACTIONS_FILE="$PROJECT_ROOT/transactions/transactions.json"

echo "=========================================="
echo "  Local Data Teardown"
echo "=========================================="
echo ""
echo "This script will reset the following files to empty JSON objects:"
echo "  - transactions/users.json"
echo "  - transactions/transactions.json"
echo ""

if [ ! -f "$USERS_FILE" ]; then
    echo "❌ Missing file: $USERS_FILE"
    exit 1
fi

if [ ! -f "$TRANSACTIONS_FILE" ]; then
    echo "❌ Missing file: $TRANSACTIONS_FILE"
    exit 1
fi

printf '{}\n' > "$USERS_FILE"
printf '{}\n' > "$TRANSACTIONS_FILE"

echo "✅ Reset transactions/users.json"
echo "✅ Reset transactions/transactions.json"
echo ""
echo "=========================================="
echo "✅ Local data teardown complete!"
echo "=========================================="

# Made with Bob
