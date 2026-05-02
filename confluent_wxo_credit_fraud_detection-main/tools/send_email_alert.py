"""Tool for sending email alerts about fraudulent transactions using Gmail."""

import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any

from ibm_watsonx_orchestrate.agent_builder.tools import tool, ToolPermission
from ibm_watsonx_orchestrate.run import connections
from ibm_watsonx_orchestrate.agent_builder.connections import ConnectionType

CONNECTION_GMAIL = 'gmail-credentials'


@tool(
    name="send_email_alert",
    display_name="Send Email Alert",
    description="Sends an email alert to the customer about a potentially fraudulent transaction using Gmail",
    permission=ToolPermission.READ_WRITE,
    expected_credentials=[
        {"app_id": CONNECTION_GMAIL, "type": ConnectionType.KEY_VALUE}
    ] # type: ignore
)
def send_email_alert(
    transaction_id: str,
    customer_email: str,
    risk_score: float,
    transaction_amount: float,
    merchant_name: str,
    research_assessment: str = "No detailed assessment provided",
) -> str:
    """Sends an email alert to the customer about a potentially fraudulent transaction.

    Args:
        transaction_id (str): The unique identifier for the transaction.
        customer_email (str): The email address of the customer.
        risk_score (float): The risk score of the transaction (0-100).
        transaction_amount (float): The amount of the transaction.
        merchant_name (str): The name of the merchant.
        research_assessment (str): Detailed fraud analysis from the transaction research agent.

    Returns:
        str: Confirmation message indicating the email was sent successfully.
    """
    
    # Build email subject
    subject = f"FRAUD ALERT - Transaction {transaction_id} Requires Your Attention"
    
    # Build email body
    email_body = f"""FRAUD ALERT - Action Required

Dear Customer,

We have detected a potentially fraudulent transaction on your account:

Transaction ID: {transaction_id}
Merchant: {merchant_name}
Amount: ${transaction_amount:.2f}
Risk Score: {risk_score}/100

FRAUD ANALYSIS:
{research_assessment}

If you did not authorize this transaction, please contact us immediately at 1-800-FRAUD-HELP or reply to this email.

For your security, we have taken the following actions:
- Frozen the card associated with this transaction
- Sent a notification to your banking app
- Created a fraud investigation case

Best regards,
Your Banking Security Team
"""
    
    try:
        # Access credentials from the key_value connection
        conn = connections.key_value(CONNECTION_GMAIL)
        sender_email = conn["GMAIL_USER"]
        app_password = conn["GMAIL_APP_PASSWORD"]
        
        # Create the email
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = customer_email
        msg["Subject"] = subject
        msg.attach(MIMEText(email_body, "plain"))
        
        # Connect to Gmail SMTP server
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
        
        # Send email
        server.sendmail(sender_email, customer_email, msg.as_string())
        server.quit()
        
        return f"Email alert sent successfully to {customer_email} for transaction {transaction_id} (Risk Score: {risk_score})"
    
    except KeyError as e:
        error_msg = f"Missing Gmail credential: {str(e)}"
        return f"Failed to send email: {error_msg}. Please configure Gmail credentials."
    except smtplib.SMTPAuthenticationError:
        return f"Failed to send email: Gmail authentication failed. Please verify GMAIL_USER and GMAIL_APP_PASSWORD credentials."
    except smtplib.SMTPException as e:
        return f"Failed to send email: SMTP error - {str(e)}"
    except Exception as e:
        return f"Failed to send email: {str(e)}"