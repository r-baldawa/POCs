"""Tool for raising a ServiceNow incident for high-risk fraudulent transactions."""

import json
from typing import Dict, Any, Optional

import requests
from requests.auth import HTTPBasicAuth
from pydantic import Field, BaseModel

from ibm_watsonx_orchestrate.agent_builder.tools import tool, ToolPermission
from ibm_watsonx_orchestrate.run import connections
from ibm_watsonx_orchestrate.agent_builder.connections import ConnectionType

CONNECTION_SNOW = 'service-now'


class ServiceNowIncidentResponse(BaseModel):
    """
    Represents the response received after creating a ServiceNow incident.
    """
    incident_number: str = Field(..., description='The incident number assigned by ServiceNow')
    sys_id: str = Field(..., description='The system ID of the created incident')


class ServiceNowIncident(BaseModel):
    """
    Represents the details of a ServiceNow incident.
    """
    incident_number: str = Field(..., description='The incident number assigned by ServiceNow')
    short_description: str = Field(..., description='A brief summary of the incident')
    description: Optional[str] = Field(None, description='Detailed information about the incident')
    state: str = Field(..., description='Current state of the incident')
    urgency: str = Field(..., description='Urgency level of the incident')
    created_on: str = Field(..., description='The date and time the incident was created')


@tool(
    name="raise_servicenow_request",
    display_name="Raise ServiceNow Request",
    description="Creates a ServiceNow incident ticket for high-risk fraudulent transactions requiring investigation",
    permission=ToolPermission.READ_WRITE,
    expected_credentials=[
        {"app_id": CONNECTION_SNOW, "type": ConnectionType.BASIC_AUTH}
    ] # type: ignore
)
def raise_servicenow_request(
    transaction_id: str,
    customer_id: str,
    risk_score: float,
    transaction_amount: float,
    merchant_name: str,
    card_number: str,
    transaction_details: str,
    research_assessment: str = "No detailed assessment provided",
    priority: str = "high",
    category: str = "Fraud Investigation"
) -> str:
    """Creates a ServiceNow incident ticket for high-risk fraudulent transactions.

    Args:
        transaction_id (str): The unique identifier for the transaction.
        customer_id (str): The unique identifier for the customer.
        risk_score (float): The risk score of the transaction (0-100).
        transaction_amount (float): The amount of the transaction.
        merchant_name (str): The name of the merchant.
        card_number (str): The card number involved (last 4 digits or masked format).
        transaction_details (str): Additional transaction details as JSON string or dict.
        research_assessment (str): Detailed fraud analysis from the transaction research agent.
        priority (str): Priority level of the incident (low, medium, high, critical). Defaults to "high".
        category (str): Category of the incident. Defaults to "Fraud Investigation".

    Returns:
        str: Confirmation message with the ServiceNow incident number and details.
    """
    
    # Parse transaction_details if it's a string
    if isinstance(transaction_details, str):
        try:
            transaction_details_dict = json.loads(transaction_details)
        except json.JSONDecodeError:
            transaction_details_dict = {"raw": transaction_details}
    else:
        transaction_details_dict = transaction_details
    
    # Map priority to ServiceNow urgency levels (1=High, 2=Medium, 3=Low)
    urgency_map = {
        "critical": 1,
        "high": 1,
        "medium": 2,
        "low": 3
    }
    urgency = urgency_map.get(priority.lower(), 1)
    
    # Build short description
    short_description = f"High-Risk Fraud Alert - Transaction {transaction_id}"
    
    # Build detailed description
    description = f"""Fraudulent Transaction Detected - Requires Investigation

Transaction Details:
- Transaction ID: {transaction_id}
- Customer ID: {customer_id}
- Risk Score: {risk_score}/100
- Amount: ${transaction_amount:.2f}
- Merchant: {merchant_name}
- Card: {card_number}

FRAUD ANALYSIS:
{research_assessment}

Additional Information:
{json.dumps(transaction_details_dict, indent=2)}

Actions Taken:
- Email alert sent to customer
- Push notification sent to banking app
- Card has been frozen

Next Steps:
- Contact customer to verify transaction
- Review transaction patterns
- Investigate merchant for fraud patterns
- Update fraud detection rules if necessary
"""
    
    try:
        # Get ServiceNow credentials from connection
        creds = connections.basic_auth(CONNECTION_SNOW)
        base_url = creds.url
        url = f"{base_url}/api/now/table/incident"
        
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        payload = {
            'short_description': short_description,
            'description': description,
            'urgency': urgency,
            'category': category,
            'assignment_group': 'Fraud Investigation Team',
            'caller_id': customer_id,
            'contact_type': 'Alert',
            'u_transaction_id': transaction_id,
            'u_risk_score': risk_score
        }
        
        # Create the incident
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            auth=HTTPBasicAuth(creds.username, creds.password)
        )
        response.raise_for_status()
        data = response.json()['result']
        
        incident_number = data['number']
        sys_id = data['sys_id']
        
        # Get full incident details
        url = f"{base_url}/api/now/table/incident/{sys_id}"
        response = requests.get(
            url,
            headers=headers,
            auth=HTTPBasicAuth(creds.username, creds.password)
        )
        response.raise_for_status()
        data = response.json()['result']
        
        # Return success message
        return f"ServiceNow incident {incident_number} created successfully for transaction {transaction_id}. Priority: {priority.upper()}. Assigned to Fraud Investigation Team. Risk Score: {risk_score}. Incident SysID: {sys_id}"
        
    except requests.exceptions.RequestException as e:
        # Handle API errors
        error_msg = f"Failed to create ServiceNow incident for transaction {transaction_id}: {str(e)}"
        return f"ERROR: {error_msg}. Please create incident manually or contact support."
    except Exception as e:
        # Handle other errors
        error_msg = f"Unexpected error creating ServiceNow incident for transaction {transaction_id}: {str(e)}"
        return f"ERROR: {error_msg}. Please create incident manually or contact support."