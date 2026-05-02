from ibm_watsonx_orchestrate.agent_builder.tools import tool
from typing import Dict

@tool(
    name="get_risk_scores",
    description="Retrieves fraud risk scores for a specific country and merchant category code (MCC)"
)
def get_risk_scores(country: str, mcc: str) -> Dict:
    """
    Retrieves risk assessment scores for a given country and MCC combination.
    
    Args:
        country (str): Two-letter ISO country code (e.g., 'US', 'GB', 'CN')
        mcc (str): Four-digit Merchant Category Code (e.g., '5411' for grocery stores)
    
    Returns:
        Dict: Risk score information containing:
            - country: The country code
            - country_risk_score: Risk score for the country (0-100, higher = riskier)
            - country_risk_level: Risk level (low/medium/high)
            - mcc: The merchant category code
            - mcc_category: Human-readable category name
            - mcc_risk_score: Risk score for the MCC (0-100, higher = riskier)
            - mcc_risk_level: Risk level (low/medium/high)
            - combined_risk_score: Weighted combined risk score
    """
    
    # TODO: Replace with actual API call to your risk scoring service
    # Example implementation:
    # import requests
    # response = requests.get(
    #     f"https://api.example.com/risk-scores",
    #     params={"country": country, "mcc": mcc},
    #     headers={"Authorization": f"Bearer {api_token}"}
    # )
    # return response.json()
    
    # Mock risk scoring logic based on industry standards
    country_risk_map = {
        "US": {"score": 15, "level": "low"},
        "CA": {"score": 18, "level": "low"},
        "GB": {"score": 20, "level": "low"},
        "DE": {"score": 22, "level": "low"},
        "FR": {"score": 23, "level": "low"},
        "AU": {"score": 19, "level": "low"},
        "JP": {"score": 21, "level": "low"},
        "BR": {"score": 45, "level": "medium"},
        "IN": {"score": 42, "level": "medium"},
        "CN": {"score": 48, "level": "medium"},
        "MX": {"score": 50, "level": "medium"},
        "RU": {"score": 75, "level": "high"},
        "NG": {"score": 80, "level": "high"},
        "PK": {"score": 78, "level": "high"},
        "VE": {"score": 85, "level": "high"}
    }
    
    mcc_categories = {
        # Low Risk - Essential Services
        "5411": {"name": "Grocery Stores, Supermarkets", "score": 10, "level": "low"},
        "5541": {"name": "Service Stations (Gas)", "score": 15, "level": "low"},
        "5912": {"name": "Drug Stores and Pharmacies", "score": 12, "level": "low"},
        "5814": {"name": "Fast Food Restaurants", "score": 18, "level": "low"},
        "5812": {"name": "Eating Places, Restaurants", "score": 20, "level": "low"},
        "5310": {"name": "Discount Stores", "score": 22, "level": "low"},
        "5311": {"name": "Department Stores", "score": 20, "level": "low"},
        
        # Medium Risk - Retail & Services
        "5732": {"name": "Electronics Stores", "score": 35, "level": "medium"},
        "5999": {"name": "Miscellaneous Retail", "score": 40, "level": "medium"},
        "5944": {"name": "Jewelry Stores", "score": 45, "level": "medium"},
        "5661": {"name": "Shoe Stores", "score": 30, "level": "medium"},
        "5651": {"name": "Family Clothing Stores", "score": 32, "level": "medium"},
        "6211": {"name": "Securities Brokers/Dealers", "score": 55, "level": "medium"},
        "4814": {"name": "Telecommunication Services", "score": 38, "level": "medium"},
        
        # High Risk - Digital & High-Value
        "5816": {"name": "Digital Goods: Games, Apps", "score": 70, "level": "high"},
        "5817": {"name": "Digital Goods: Media", "score": 68, "level": "high"},
        "7995": {"name": "Gambling, Betting, Casinos", "score": 85, "level": "high"},
        "5967": {"name": "Direct Marketing - Inbound", "score": 72, "level": "high"},
        "5966": {"name": "Direct Marketing - Outbound", "score": 75, "level": "high"},
        "6051": {"name": "Cryptocurrency", "score": 90, "level": "high"},
        "7273": {"name": "Dating Services", "score": 78, "level": "high"},
        "5122": {"name": "Drugs, Proprietaries", "score": 65, "level": "high"}
    }
    
    # Get country risk data
    country_upper = country.upper()
    country_data = country_risk_map.get(
        country_upper, 
        {"score": 50, "level": "medium"}  # Default for unknown countries
    )
    
    # Get MCC risk data
    mcc_data = mcc_categories.get(
        mcc, 
        {"name": "Unknown Category", "score": 50, "level": "medium"}  # Default for unknown MCCs
    )
    
    # Calculate combined risk score (weighted average: 40% country, 60% MCC)
    # MCC is weighted higher as merchant type is often more indicative of fraud
    combined_score = int(country_data["score"] * 0.4 + mcc_data["score"] * 0.6)
    
    # Determine combined risk level
    if combined_score < 30:
        combined_level = "low"
    elif combined_score < 60:
        combined_level = "medium"
    else:
        combined_level = "high"
    
    return {
        "country": country_upper,
        "country_risk_score": country_data["score"],
        "country_risk_level": country_data["level"],
        "mcc": mcc,
        "mcc_category": mcc_data["name"],
        "mcc_risk_score": mcc_data["score"],
        "mcc_risk_level": mcc_data["level"],
        "combined_risk_score": combined_score,
        "combined_risk_level": combined_level
    }

# Made with Bob
