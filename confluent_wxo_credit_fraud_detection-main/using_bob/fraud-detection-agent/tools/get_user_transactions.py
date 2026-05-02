from ibm_watsonx_orchestrate.agent_builder.tools import tool
from typing import List, Dict
from datetime import datetime, timedelta

@tool(
    name="get_user_transactions",
    description="Retrieves recent transaction history for a user to establish spending patterns"
)
def get_user_transactions(user_id: str, limit: int = 10) -> List[Dict]:
    """
    Retrieves the user's recent transaction history to analyze spending patterns.
    
    Args:
        user_id (str): The unique identifier for the credit card user
        limit (int): Maximum number of recent transactions to retrieve (default: 10)
    
    Returns:
        List[Dict]: List of recent transactions containing:
            - transaction_id: Unique transaction identifier
            - amount: Transaction amount in USD
            - merchant_name: Name of the merchant
            - mcc: Merchant Category Code
            - country: Country where transaction occurred
            - timestamp: ISO 8601 timestamp of transaction
            - status: Transaction status (approved/declined)
    """
    
    # TODO: Replace with actual API call to your transaction database
    # Example implementation:
    # import requests
    # response = requests.get(
    #     f"https://api.example.com/users/{user_id}/transactions",
    #     params={"limit": limit},
    #     headers={"Authorization": f"Bearer {api_token}"}
    # )
    # return response.json()
    
    # Mock data for demonstration - simulates realistic transaction patterns
    base_time = datetime.now()
    
    mock_transactions = [
        {
            "transaction_id": "txn_001",
            "amount": 45.99,
            "merchant_name": "Local Grocery Store",
            "mcc": "5411",
            "country": "US",
            "timestamp": (base_time - timedelta(days=1, hours=9)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_002",
            "amount": 89.50,
            "merchant_name": "Shell Gas Station",
            "mcc": "5541",
            "country": "US",
            "timestamp": (base_time - timedelta(days=2, hours=15)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_003",
            "amount": 125.00,
            "merchant_name": "Olive Garden Restaurant",
            "mcc": "5812",
            "country": "US",
            "timestamp": (base_time - timedelta(days=3, hours=19)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_004",
            "amount": 32.75,
            "merchant_name": "Starbucks Coffee",
            "mcc": "5814",
            "country": "US",
            "timestamp": (base_time - timedelta(days=4, hours=8)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_005",
            "amount": 156.80,
            "merchant_name": "Target Store",
            "mcc": "5310",
            "country": "US",
            "timestamp": (base_time - timedelta(days=5, hours=14)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_006",
            "amount": 67.25,
            "merchant_name": "Amazon.com",
            "mcc": "5999",
            "country": "US",
            "timestamp": (base_time - timedelta(days=6, hours=20)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_007",
            "amount": 42.00,
            "merchant_name": "CVS Pharmacy",
            "mcc": "5912",
            "country": "US",
            "timestamp": (base_time - timedelta(days=7, hours=11)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_008",
            "amount": 95.50,
            "merchant_name": "Best Buy Electronics",
            "mcc": "5732",
            "country": "US",
            "timestamp": (base_time - timedelta(days=8, hours=16)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_009",
            "amount": 28.99,
            "merchant_name": "McDonald's",
            "mcc": "5814",
            "country": "US",
            "timestamp": (base_time - timedelta(days=9, hours=12)).isoformat() + "Z",
            "status": "approved"
        },
        {
            "transaction_id": "txn_010",
            "amount": 78.40,
            "merchant_name": "Whole Foods Market",
            "mcc": "5411",
            "country": "US",
            "timestamp": (base_time - timedelta(days=10, hours=17)).isoformat() + "Z",
            "status": "approved"
        }
    ]
    
    return mock_transactions[:limit]

# Made with Bob
