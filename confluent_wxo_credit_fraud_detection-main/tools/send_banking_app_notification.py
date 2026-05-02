"""Tool for sending push notifications to the banking mobile app."""

from ibm_watsonx_orchestrate.agent_builder.tools import tool
from typing import Dict, Any


@tool(
    name="send_banking_app_notification",
    display_name="Send Banking App Notification",
    description="Sends a push notification to the customer's banking mobile app about a potentially fraudulent transaction"
)
def send_banking_app_notification(
    transaction_id: str,
    customer_id: str,
    risk_score: float,
    transaction_amount: float,
    merchant_name: str,
    notification_priority: str = "high",
    research_assessment: str = "No detailed assessment provided"
) -> str:
    """Sends a push notification to the customer's banking mobile app.

    Args:
        transaction_id (str): The unique identifier for the transaction.
        customer_id (str): The unique identifier for the customer.
        risk_score (float): The risk score of the transaction (0-100).
        transaction_amount (float): The amount of the transaction.
        merchant_name (str): The name of the merchant.
        notification_priority (str): Priority level of the notification (low, medium, high). Defaults to "high".
        research_assessment (str): Detailed fraud analysis from the transaction research agent.

    Returns:
        str: Confirmation message indicating the notification was sent successfully.
    """
    # In a real implementation, this would integrate with a push notification service
    # (e.g., Firebase Cloud Messaging, Apple Push Notification Service)
    
    notification_title = "Fraud Alert"
    notification_body = f"Suspicious transaction detected at {merchant_name} for ${transaction_amount:.2f}. Tap to review."
    
    notification_data = {
        "transaction_id": transaction_id,
        "customer_id": customer_id,
        "risk_score": risk_score,
        "amount": transaction_amount,
        "merchant": merchant_name,
        "priority": notification_priority,
        "action_required": True,
        "deep_link": f"bankingapp://transactions/{transaction_id}",
        "fraud_analysis": research_assessment
    }
    
    # Simulate push notification sending
    print(f"[PUSH NOTIFICATION] Sending to customer: {customer_id}")
    print(f"[PUSH NOTIFICATION] Priority: {notification_priority.upper()}")
    print(f"[PUSH NOTIFICATION] Title: {notification_title}")
    print(f"[PUSH NOTIFICATION] Body: {notification_body}")
    print(f"[PUSH NOTIFICATION] Data: {notification_data}")
    
    return f"Push notification sent successfully to customer {customer_id} for transaction {transaction_id} (Risk Score: {risk_score})"

# Made with Bob