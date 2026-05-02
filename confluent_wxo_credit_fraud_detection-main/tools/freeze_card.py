"""Tool for freezing a customer's card due to fraudulent activity."""

from ibm_watsonx_orchestrate.agent_builder.tools import tool
from typing import Dict, Any


@tool(
    name="freeze_card",
    display_name="Freeze Card",
    description="Freezes a customer's card to prevent further fraudulent transactions"
)
def freeze_card(
    card_number: str,
    customer_id: str,
    transaction_id: str,
    risk_score: float,
    reason: str = "Suspected fraudulent activity"
) -> str:
    """Freezes a customer's card to prevent further fraudulent transactions.

    Args:
        card_number (str): The card number to freeze (last 4 digits or masked format).
        customer_id (str): The unique identifier for the customer.
        transaction_id (str): The transaction ID that triggered the freeze.
        risk_score (float): The risk score of the transaction (0-100).
        reason (str): The reason for freezing the card. Defaults to "Suspected fraudulent activity".

    Returns:
        str: Confirmation message indicating the card was frozen successfully.
    """
    # In a real implementation, this would integrate with the card management system
    # to actually freeze the card in the banking core system
    
    freeze_details = {
        "card_number": card_number,
        "customer_id": customer_id,
        "transaction_id": transaction_id,
        "risk_score": risk_score,
        "reason": reason,
        "freeze_timestamp": "2026-04-27T16:10:00Z",  # Would use actual timestamp
        "status": "FROZEN",
        "can_be_unfrozen": True,
        "unfreeze_method": "customer_service_or_app"
    }
    
    # Simulate card freeze
    print(f"[CARD FREEZE] Freezing card: {card_number}")
    print(f"[CARD FREEZE] Customer ID: {customer_id}")
    print(f"[CARD FREEZE] Reason: {reason}")
    print(f"[CARD FREEZE] Triggering Transaction: {transaction_id}")
    print(f"[CARD FREEZE] Risk Score: {risk_score}")
    print(f"[CARD FREEZE] Status: FROZEN")
    print(f"[CARD FREEZE] Details: {freeze_details}")
    
    return f"Card {card_number} has been frozen successfully for customer {customer_id}. Transaction {transaction_id} triggered the freeze (Risk Score: {risk_score}). Customer can unfreeze via app or customer service."

# Made with Bob