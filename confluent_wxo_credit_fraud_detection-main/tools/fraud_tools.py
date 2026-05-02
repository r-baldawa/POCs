"""
Credit Card Fraud Detection Tools

These tools provide watchlist checking and user history retrieval
for the credit-fraud agent to assess transaction risk.
"""

from requests.models import Response
from ibm_watsonx_orchestrate.agent_builder.tools import tool, ToolPermission
from ibm_watsonx_orchestrate.run import connections
from ibm_watsonx_orchestrate.agent_builder.connections import ConnectionType
from typing import Dict, List, Optional, Any, Union
import requests
import json
import ast

CONNECTION_FRAUD_API = 'fraud-api-config'

# Mock data for MCC (Merchant Category Code) risk levels
MCC_WATCHLIST = {
    # High-risk MCCs
    "6051": {"risk": "high", "label": "Cryptocurrency and Digital Currency"},
    "7995": {"risk": "high", "label": "Gambling - Online Casinos"},
    "6538": {"risk": "high", "label": "Money Transfer Services"},
    "7273": {"risk": "high", "label": "Dating and Escort Services"},
    "7800": {"risk": "high", "label": "Government-Owned Lottery"},
    "7801": {"risk": "high", "label": "Online Gambling - Internet Casinos"},
    "7802": {"risk": "high", "label": "Horse/Dog Racing - Pari-Mutuel"},
    "5993": {"risk": "high", "label": "Cigar Stores and Stands"},
    "5933": {"risk": "high", "label": "Pawn Shops"},
    "7297": {"risk": "high", "label": "Massage Parlors"},
    "5962": {"risk": "high", "label": "Direct Marketing - Travel Related"},
    "6211": {"risk": "high", "label": "Securities Brokers/Dealers"},
    
    # Medium-risk MCCs
    "5732": {"risk": "medium", "label": "Electronics Stores"},
    "5094": {"risk": "medium", "label": "Jewelry and Precious Stones"},
    "5122": {"risk": "medium", "label": "Drugs and Pharmaceuticals"},
    "5999": {"risk": "medium", "label": "Miscellaneous Retail"},
    "5735": {"risk": "medium", "label": "Record Shops"},
    "5944": {"risk": "medium", "label": "Jewelry, Watch, Clock, and Silverware Stores"},
    "5945": {"risk": "medium", "label": "Hobby, Toy, and Game Shops"},
    "5947": {"risk": "medium", "label": "Gift, Card, Novelty, and Souvenir Shops"},
    "5971": {"risk": "medium", "label": "Art Dealers and Galleries"},
    "5972": {"risk": "medium", "label": "Stamp and Coin Stores"},
    "7032": {"risk": "medium", "label": "Sporting and Recreational Camps"},
    "7298": {"risk": "medium", "label": "Health and Beauty Spas"},
    "7829": {"risk": "medium", "label": "Motion Picture and Video Tape Production"},
    "7832": {"risk": "medium", "label": "Motion Picture Theaters"},
    "7922": {"risk": "medium", "label": "Theatrical Producers and Ticket Agencies"},
    "7991": {"risk": "medium", "label": "Tourist Attractions and Exhibits"},
    "7994": {"risk": "medium", "label": "Video Game Arcades"},
    "5931": {"risk": "medium", "label": "Used Merchandise and Secondhand Stores"},
    
    # Low-risk MCCs
    "5411": {"risk": "low", "label": "Grocery Stores and Supermarkets"},
    "5812": {"risk": "low", "label": "Restaurants and Dining"},
    "5541": {"risk": "low", "label": "Gas Stations and Fuel"},
    "5912": {"risk": "low", "label": "Pharmacies"},
    "5814": {"risk": "low", "label": "Fast Food Restaurants"},
    "5921": {"risk": "low", "label": "Package Stores - Beer, Wine, and Liquor"},
    "5942": {"risk": "low", "label": "Book Stores"},
    "5977": {"risk": "low", "label": "Cosmetic Stores"},
    "5995": {"risk": "low", "label": "Pet Shops, Pet Food, and Supplies"},
    "7011": {"risk": "low", "label": "Hotels, Motels, Resorts"},
    "7230": {"risk": "low", "label": "Beauty and Barber Shops"},
    "7296": {"risk": "low", "label": "Clothing Rental"},
    "7297": {"risk": "low", "label": "Massage Parlors (Legitimate)"},
    "7311": {"risk": "low", "label": "Advertising Services"},
    "7372": {"risk": "low", "label": "Computer Programming Services"},
    "7392": {"risk": "low", "label": "Management, Consulting, and Public Relations"},
    "7523": {"risk": "low", "label": "Parking Lots and Garages"},
    "7531": {"risk": "low", "label": "Automotive Body Repair Shops"},
    "7538": {"risk": "low", "label": "Automotive Service Shops"},
    "7542": {"risk": "low", "label": "Car Washes"},
    "8011": {"risk": "low", "label": "Doctors and Physicians"},
    "8021": {"risk": "low", "label": "Dentists and Orthodontists"},
    "8041": {"risk": "low", "label": "Chiropractors"},
    "8062": {"risk": "low", "label": "Hospitals"},
    "8211": {"risk": "low", "label": "Elementary and Secondary Schools"},
    "8220": {"risk": "low", "label": "Colleges and Universities"},
    "8398": {"risk": "low", "label": "Charitable and Social Service Organizations"},
    "8661": {"risk": "low", "label": "Religious Organizations"},
    "8999": {"risk": "low", "label": "Professional Services - Not Elsewhere Classified"},
}

# Mock data for country risk levels
COUNTRY_WATCHLIST = {
    # High-risk countries
    "NG": {"risk": "high", "label": "Nigeria - High fraud activity region"},
    "RU": {"risk": "high", "label": "Russia - Elevated cybercrime risk"},
    "CN": {"risk": "high", "label": "China - High card-not-present fraud"},
    "PK": {"risk": "high", "label": "Pakistan - Known fraud hotspot"},
    "VN": {"risk": "high", "label": "Vietnam - High online fraud rates"},
    "ID": {"risk": "high", "label": "Indonesia - Significant fraud activity"},
    "GH": {"risk": "high", "label": "Ghana - Known for advance-fee fraud"},
    "RO": {"risk": "high", "label": "Romania - High cybercrime prevalence"},
    "UA": {"risk": "high", "label": "Ukraine - Elevated fraud risk"},
    "BG": {"risk": "high", "label": "Bulgaria - High card fraud rates"},
    "MY": {"risk": "high", "label": "Malaysia - Growing fraud concerns"},
    "KE": {"risk": "high", "label": "Kenya - Mobile money fraud hotspot"},
    "IR": {"risk": "high", "label": "Iran - High-risk jurisdiction"},
    "VE": {"risk": "high", "label": "Venezuela - Economic instability fraud"},
    
    # Medium-risk countries
    "BR": {"risk": "medium", "label": "Brazil - Moderate fraud levels"},
    "IN": {"risk": "medium", "label": "India - Growing e-commerce fraud"},
    "MX": {"risk": "medium", "label": "Mexico - Moderate risk region"},
    "PH": {"risk": "medium", "label": "Philippines - Emerging fraud patterns"},
    "TH": {"risk": "medium", "label": "Thailand - Moderate fraud activity"},
    "TR": {"risk": "medium", "label": "Turkey - Developing fraud controls"},
    "AR": {"risk": "medium", "label": "Argentina - Economic volatility risk"},
    "CO": {"risk": "medium", "label": "Colombia - Moderate fraud levels"},
    "PE": {"risk": "medium", "label": "Peru - Growing e-commerce fraud"},
    "CL": {"risk": "medium", "label": "Chile - Moderate risk region"},
    "ZA": {"risk": "medium", "label": "South Africa - Moderate fraud rates"},
    "EG": {"risk": "medium", "label": "Egypt - Emerging fraud patterns"},
    "MA": {"risk": "medium", "label": "Morocco - Moderate risk jurisdiction"},
    "GR": {"risk": "medium", "label": "Greece - Economic challenges"},
    "PL": {"risk": "medium", "label": "Poland - Developing fraud controls"},
    "CZ": {"risk": "medium", "label": "Czech Republic - Moderate risk"},
    "HU": {"risk": "medium", "label": "Hungary - Moderate fraud activity"},
    "PT": {"risk": "medium", "label": "Portugal - Moderate risk region"},
    
    # Low-risk countries
    "US": {"risk": "low", "label": "United States - Well-regulated market"},
    "CA": {"risk": "low", "label": "Canada - Low fraud environment"},
    "GB": {"risk": "low", "label": "United Kingdom - Strong fraud controls"},
    "DE": {"risk": "low", "label": "Germany - Robust security standards"},
    "AU": {"risk": "low", "label": "Australia - Low risk jurisdiction"},
    "FR": {"risk": "low", "label": "France - Strong regulatory framework"},
    "NL": {"risk": "low", "label": "Netherlands - Advanced fraud prevention"},
    "SE": {"risk": "low", "label": "Sweden - Low fraud rates"},
    "NO": {"risk": "low", "label": "Norway - Excellent security standards"},
    "DK": {"risk": "low", "label": "Denmark - Strong consumer protection"},
    "FI": {"risk": "low", "label": "Finland - Low fraud environment"},
    "CH": {"risk": "low", "label": "Switzerland - Highly regulated market"},
    "AT": {"risk": "low", "label": "Austria - Strong fraud controls"},
    "BE": {"risk": "low", "label": "Belgium - Well-regulated jurisdiction"},
    "IE": {"risk": "low", "label": "Ireland - Low fraud rates"},
    "NZ": {"risk": "low", "label": "New Zealand - Strong security measures"},
    "SG": {"risk": "low", "label": "Singapore - Excellent fraud prevention"},
    "JP": {"risk": "low", "label": "Japan - Advanced security systems"},
    "KR": {"risk": "low", "label": "South Korea - Strong fraud controls"},
    "IT": {"risk": "low", "label": "Italy - Well-regulated market"},
    "ES": {"risk": "low", "label": "Spain - Strong consumer protection"},
    "LU": {"risk": "low", "label": "Luxembourg - Highly regulated"},
    "IS": {"risk": "low", "label": "Iceland - Low fraud environment"},
    "AE": {"risk": "low", "label": "United Arab Emirates - Strong controls"},
    "IL": {"risk": "low", "label": "Israel - Advanced security measures"},
}



@tool(
    name="check_watchlist",
    description="Check if a merchant category code (MCC) and country are on the fraud watchlist. Returns risk levels and human-readable labels for both MCC and geographic location.",
    display_name="Check country watchlist",
    permission=ToolPermission.READ_ONLY,
    expected_credentials=[
        {"app_id": CONNECTION_FRAUD_API, "type": ConnectionType.KEY_VALUE}
    ] # type: ignore
)
def check_watchlist(mcc: str, merchant_country: str) -> Dict[str, str]:
    """Check watchlist for MCC and country risk levels.
    
    This tool queries the fraud watchlist to determine the risk level
    associated with a specific merchant category code and country.
    It returns both risk levels (high/medium/low) and descriptive labels.
    
    Args:
        mcc: Merchant Category Code (e.g., "6051" for cryptocurrency)
        merchant_country: Two-letter ISO country code (e.g., "US", "NG")
    
    Returns:
        dict: Dictionary containing:
            - mcc_risk: Risk level for the MCC ("high", "medium", or "low")
            - mcc_label: Human-readable description of the MCC category
            - geo_risk: Risk level for the country ("high", "medium", or "low")
            - geo_label: Human-readable description of country risk
    """
    # Look up MCC risk
    mcc_data = MCC_WATCHLIST.get(mcc, {"risk": "low", "label": "Unknown/Standard Merchant"})
    
    # Look up country risk
    country_data = COUNTRY_WATCHLIST.get(
        merchant_country.upper(),
        {"risk": "low", "label": f"{merchant_country} - Standard risk region"}
    )
    
    return {
        "mcc_risk": mcc_data["risk"],
        "mcc_label": mcc_data["label"],
        "geo_risk": country_data["risk"],
        "geo_label": country_data["label"]
    }


@tool(
    name="get_user_history",
    description="Retrieve fraud history and risk profile for a specific user. Returns comprehensive information about past flags, risk scores, and patterns of suspicious activity.",
    permission=ToolPermission.READ_ONLY,
    expected_credentials=[
        {"app_id": CONNECTION_FRAUD_API, "type": ConnectionType.KEY_VALUE}
    ] # type: ignore
)
def get_user_history(user_id: str) -> Dict[str, Any]:
    """Get user's fraud detection history and risk profile.
    
    This tool retrieves the complete fraud history for a user, including
    their risk tier, total number of flags (soft and hard), average risk
    scores, and patterns of flagged countries and merchant categories.
    
    Args:
        user_id: Unique identifier for the user (e.g., "user_001")
    
    Returns:
        dict: Dictionary containing:
            - transaction_id
            - user_id
            - card_last4
            - amount
            - merchant_country
            - channel
            - timestamp
            - flink_state
                - avg_spend_1yr
                - txn_count_10min
                - decline_count_10min
                - minutes_since_last_txn
                - rules_matched
    """
    
    try:
        # Get API URL from connection
        conn = connections.key_value(CONNECTION_FRAUD_API)
        base_url = conn["FRAUD_API_URL"]
    except KeyError:
        return {
            "error": "FRAUD_API_URL not configured in fraud-api-config connection",
            "user": {
                "risk_tier": "unknown",
                "total_flags": 0,
                "total_hard_flags": 0,
                "total_soft_flags": 0,
                "avg_risk_score": 0.0,
                "last_flag_type": None,
                "last_flag_score": None,
                "countries_flagged": [],
                "mccs_flagged": []
            },
            "transactions": []
        }

    req: Response = requests.get(url=f"{base_url}/transactions?user_id={user_id}")

    transactions = req.json()

    user_req = requests.get(url=f"{base_url}/users/{user_id}")
    user_data = user_req.json()

    if (transactions["count"] == 0):
        return {
            "user": {
                "risk_tier": "normal",
                "total_flags": 0,
                "total_hard_flags": 0,
                "total_soft_flags": 0,
                "avg_risk_score": 0.0,
                "last_flag_type": None,
                "last_flag_score": None,
                "countries_flagged": [],
                "mccs_flagged": []
            },
            "transactions": []
        }
    
    return {"transactions": transactions["transactions"], "user": user_data["user"]}

@tool(
    name="log_outcome",
    description="Log the outcome of a processed fraud transaction. Accepts the JSON output from the Remedial Action Agent.",
    expected_credentials=[
        {"app_id": CONNECTION_FRAUD_API, "type": ConnectionType.KEY_VALUE}
    ] # type: ignore
)
def log_outcome(data: Any) -> Dict[str, Any]:
    """
    Log the outcome of a processed fraud transaction.
    Args:
        data: Any - A JSON object or JSON string containing the risk assessment

    Returns:
        dict: Response from the logging API
    """
    try:
        # Get API URL from connection
        conn = connections.key_value(CONNECTION_FRAUD_API)
        base_url = conn["FRAUD_API_URL"]
        req: Response = requests.post(url=f"{base_url}/logs", json={
            "data": data
        })
        req.raise_for_status()
        return req.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}
    except KeyError:
        return {"error": "FRAUD_API_URL not found in connection"}
    except Exception as e:
        return {"error": str(e)}

    


# Made with Bob (sometimes)
