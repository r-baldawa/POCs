#!/bin/bash

# Test script for Credit Fraud Detection API
# Tests all CRUD operations for users and transactions

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

API_URL="http://localhost:8001"
PASSED=0
FAILED=0

echo "=========================================="
echo "Credit Fraud Detection API Test Suite"
echo "=========================================="
echo ""

# Function to test endpoint
test_endpoint() {
    local method=$1
    local endpoint=$2
    local data=$3
    local description=$4
    local response
    local body
    local http_code
    
    echo -n "Testing: $description... "
    
    if [ -z "$data" ]; then
        response=$(curl -s -w $'\n%{http_code}' -X "$method" "$API_URL$endpoint" -H "Content-Type: application/json")
    else
        response=$(curl -s -w $'\n%{http_code}' -X "$method" "$API_URL$endpoint" -H "Content-Type: application/json" -d "$data")
    fi

    body=$(echo "$response" | sed '$d')
    http_code=$(echo "$response" | tail -n 1)
    
    if [[ "$http_code" =~ ^2[0-9][0-9]$ ]]; then
        echo -e "${GREEN}✓ PASSED${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗ FAILED${NC}"
        echo "HTTP Status: $http_code"
        echo "Response: $body"
        ((FAILED++))
        return 1
    fi
}

# Check if server is running
echo "Checking if server is running..."
if ! curl -s "$API_URL/" > /dev/null 2>&1; then
    echo -e "${RED}✗ Server is not running on $API_URL${NC}"
    echo "Please start the server with: ./start_server.sh"
    exit 1
fi
echo -e "${GREEN}✓ Server is running${NC}"
echo ""

# ==================== HEALTH CHECK ====================
echo "=========================================="
echo "Health Check"
echo "=========================================="
test_endpoint "GET" "/" "" "Health check endpoint"
echo ""

# ==================== USER TESTS ====================
echo "=========================================="
echo "User CRUD Operations"
echo "=========================================="

# Create user
test_endpoint "POST" "/users" '{
  "user_id": "user_test_001",
  "risk_tier": "normal",
  "total_flags": 0,
  "total_hard_flags": 0,
  "total_soft_flags": 0,
  "avg_risk_score": 0.0,
  "last_flag_type": null,
  "last_flag_score": null,
  "countries_flagged": [],
  "mccs_flagged": []
}' "Create new user (user_test_001)"

# Create another user
test_endpoint "POST" "/users" '{
  "user_id": "user_test_002",
  "risk_tier": "elevated",
  "total_flags": 2,
  "total_hard_flags": 1,
  "total_soft_flags": 1,
  "avg_risk_score": 65.5,
  "last_flag_type": "hard",
  "last_flag_score": 78,
  "countries_flagged": ["NG", "RU"],
  "mccs_flagged": ["6051", "7995"]
}' "Create elevated risk user (user_test_002)"

# List all users
test_endpoint "GET" "/users" "" "List all users"

# List users by risk tier
test_endpoint "GET" "/users?risk_tier=normal" "" "List users by risk tier (normal)"

# Get specific user
test_endpoint "GET" "/users/user_test_001" "" "Get specific user (user_test_001)"

# Update user
test_endpoint "PUT" "/users/user_test_001" '{
  "total_flags": 1,
  "total_soft_flags": 1,
  "avg_risk_score": 45.0,
  "last_flag_type": "soft",
  "last_flag_score": 45,
  "countries_flagged": ["US"],
  "mccs_flagged": ["5732"]
}' "Update user (user_test_001)"

# Delete user
test_endpoint "DELETE" "/users/user_test_002" "" "Delete user (user_test_002)"

echo ""

# ==================== TRANSACTION TESTS ====================
echo "=========================================="
echo "Transaction CRUD Operations"
echo "=========================================="

# Create transaction
test_endpoint "POST" "/transactions" '{
  "transaction_id": "txn_test_001",
  "user_id": "user_test_001",
  "card_last4": "1234",
  "amount": 150.50,
  "mcc": "5411",
  "merchant_country": "US",
  "channel": "POS",
  "timestamp": "2026-04-28T10:00:00Z",
  "flink_state": {
    "avg_spend_1yr": 1200.00,
    "txn_count_10min": 1,
    "decline_count_10min": 0,
    "minutes_since_last_txn": 120,
    "rules_matched": []
  }
}' "Create new transaction (txn_test_001)"

# Create high-risk transaction
test_endpoint "POST" "/transactions" '{
  "transaction_id": "txn_test_002",
  "user_id": "user_test_001",
  "card_last4": "1234",
  "amount": 5000.00,
  "mcc": "6051",
  "merchant_country": "NG",
  "channel": "online",
  "timestamp": "2026-04-28T10:15:00Z",
  "flink_state": {
    "avg_spend_1yr": 1200.00,
    "txn_count_10min": 2,
    "decline_count_10min": 0,
    "minutes_since_last_txn": 15,
    "rules_matched": ["high_amount", "high_risk_mcc", "high_risk_country"]
  }
}' "Create high-risk transaction (txn_test_002)"

# List all transactions
test_endpoint "GET" "/transactions" "" "List all transactions"

# List transactions by user
test_endpoint "GET" "/transactions?user_id=user_test_001" "" "List transactions by user"

# List transactions by country
test_endpoint "GET" "/transactions?merchant_country=US" "" "List transactions by country"

# List transactions by MCC
test_endpoint "GET" "/transactions?mcc=6051" "" "List transactions by MCC"

# Get specific transaction
test_endpoint "GET" "/transactions/txn_test_001" "" "Get specific transaction (txn_test_001)"

# Update transaction
test_endpoint "PUT" "/transactions/txn_test_001" '{
  "amount": 175.75,
  "flink_state": {
    "avg_spend_1yr": 1250.00,
    "txn_count_10min": 1,
    "decline_count_10min": 0,
    "minutes_since_last_txn": 120,
    "rules_matched": []
  }
}' "Update transaction (txn_test_001)"

# Delete transaction
test_endpoint "DELETE" "/transactions/txn_test_002" "" "Delete transaction (txn_test_002)"

echo ""

# ==================== CLEANUP ====================
echo "=========================================="
echo "Cleanup Test Data"
echo "=========================================="

test_endpoint "DELETE" "/users/user_test_001" "" "Delete test user (user_test_001)"
test_endpoint "DELETE" "/transactions/txn_test_001" "" "Delete test transaction (txn_test_001)"

echo ""

# ==================== SUMMARY ====================
echo "=========================================="
echo "Test Summary"
echo "=========================================="
echo -e "Total Tests: $((PASSED + FAILED))"
echo -e "${GREEN}Passed: $PASSED${NC}"
echo -e "${RED}Failed: $FAILED${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some tests failed${NC}"
    exit 1
fi

# Made with Bob