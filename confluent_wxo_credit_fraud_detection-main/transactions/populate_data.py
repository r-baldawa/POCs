#!/usr/bin/env python3
"""
Populate fake data for Credit Fraud Detection API
Generates realistic user profiles and transactions for testing
"""

import requests
import random
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any

API_URL = "http://localhost:8001"

# Configuration
NUM_USERS = 100
NUM_TRANSACTIONS = 1000

# Risk tier distribution
RISK_TIERS = {
    "normal": 0.70,      # 70% normal users
    "elevated": 0.20,    # 20% elevated risk
    "high_risk": 0.10    # 10% high risk
}

# MCC codes with risk levels
MCC_CODES = {
    # High risk
    "6051": {"risk": "high", "label": "Cryptocurrency"},
    "7995": {"risk": "high", "label": "Online Gambling"},
    "6538": {"risk": "high", "label": "Money Transfer"},
    "7273": {"risk": "high", "label": "Dating Services"},
    
    # Medium risk
    "5732": {"risk": "medium", "label": "Electronics"},
    "5094": {"risk": "medium", "label": "Jewelry"},
    "5122": {"risk": "medium", "label": "Pharmaceuticals"},
    "5999": {"risk": "medium", "label": "Misc Retail"},
    
    # Low risk
    "5411": {"risk": "low", "label": "Grocery"},
    "5812": {"risk": "low", "label": "Restaurants"},
    "5541": {"risk": "low", "label": "Gas Stations"},
    "5912": {"risk": "low", "label": "Pharmacies"},
    "4511": {"risk": "low", "label": "Airlines"},
    "3000": {"risk": "low", "label": "Hotels"},
}

# Countries with risk levels
COUNTRIES = {
    # High risk
    "NG": {"risk": "high", "label": "Nigeria"},
    "RU": {"risk": "high", "label": "Russia"},
    "CN": {"risk": "high", "label": "China"},
    "PK": {"risk": "high", "label": "Pakistan"},
    
    # Medium risk
    "BR": {"risk": "medium", "label": "Brazil"},
    "IN": {"risk": "medium", "label": "India"},
    "MX": {"risk": "medium", "label": "Mexico"},
    "PH": {"risk": "medium", "label": "Philippines"},
    
    # Low risk
    "US": {"risk": "low", "label": "United States"},
    "CA": {"risk": "low", "label": "Canada"},
    "GB": {"risk": "low", "label": "United Kingdom"},
    "DE": {"risk": "low", "label": "Germany"},
    "AU": {"risk": "low", "label": "Australia"},
    "FR": {"risk": "low", "label": "France"},
    "JP": {"risk": "low", "label": "Japan"},
}

CHANNELS = ["POS", "online", "ATM", "mobile"]


def check_server():
    """Check if API server is running"""
    try:
        response = requests.get(f"{API_URL}/")
        return response.status_code == 200
    except:
        return False


def generate_user_profile(user_id: str, risk_tier: str) -> Dict[str, Any]:
    """Generate a user profile based on risk tier"""
    
    if risk_tier == "normal":
        total_flags = random.randint(0, 2)
        total_hard_flags = 0
        total_soft_flags = total_flags
        avg_risk_score = random.uniform(0, 45) if total_flags > 0 else 0.0
        last_flag_type = "soft" if total_flags > 0 else None
        last_flag_score = int(random.uniform(40, 50)) if total_flags > 0 else None
        countries = random.sample([c for c, d in COUNTRIES.items() if d["risk"] == "low"], 
                                 min(total_flags, 2))
        mccs = random.sample([m for m, d in MCC_CODES.items() if d["risk"] == "low"], 
                           min(total_flags, 2))
    
    elif risk_tier == "elevated":
        total_flags = random.randint(2, 5)
        total_hard_flags = random.randint(0, 1)
        total_soft_flags = total_flags - total_hard_flags
        avg_risk_score = random.uniform(45, 70)
        last_flag_type = random.choice(["soft", "hard"])
        last_flag_score = int(random.uniform(50, 75))
        countries = random.sample(list(COUNTRIES.keys()), min(total_flags, 3))
        mccs = random.sample(list(MCC_CODES.keys()), min(total_flags, 3))
    
    else:  # high_risk
        total_flags = random.randint(5, 12)
        total_hard_flags = random.randint(2, 5)
        total_soft_flags = total_flags - total_hard_flags
        avg_risk_score = random.uniform(65, 85)
        last_flag_type = "hard"
        last_flag_score = int(random.uniform(75, 95))
        countries = random.sample([c for c, d in COUNTRIES.items() if d["risk"] in ["high", "medium"]], 
                                 min(total_flags, 5))
        mccs = random.sample([m for m, d in MCC_CODES.items() if d["risk"] in ["high", "medium"]], 
                           min(total_flags, 4))
    
    return {
        "user_id": user_id,
        "risk_tier": risk_tier,
        "total_flags": total_flags,
        "total_hard_flags": total_hard_flags,
        "total_soft_flags": total_soft_flags,
        "avg_risk_score": round(avg_risk_score, 2),
        "last_flag_type": last_flag_type,
        "last_flag_score": last_flag_score,
        "countries_flagged": countries,
        "mccs_flagged": mccs
    }


def generate_transaction(txn_id: str, user_profile: Dict[str, Any], timestamp: datetime) -> Dict[str, Any]:
    """Generate a transaction based on user risk profile"""
    
    risk_tier = user_profile["risk_tier"]
    
    # Select MCC based on risk tier
    if risk_tier == "high_risk" and random.random() < 0.4:
        mcc = random.choice([m for m, d in MCC_CODES.items() if d["risk"] == "high"])
    elif risk_tier == "elevated" and random.random() < 0.3:
        mcc = random.choice([m for m, d in MCC_CODES.items() if d["risk"] in ["high", "medium"]])
    else:
        mcc = random.choice(list(MCC_CODES.keys()))
    
    # Select country based on risk tier
    if risk_tier == "high_risk" and random.random() < 0.5:
        country = random.choice([c for c, d in COUNTRIES.items() if d["risk"] in ["high", "medium"]])
    elif risk_tier == "elevated" and random.random() < 0.3:
        country = random.choice([c for c, d in COUNTRIES.items() if d["risk"] in ["medium", "low"]])
    else:
        country = random.choice([c for c, d in COUNTRIES.items() if d["risk"] == "low"])
    
    # Generate amount based on risk tier
    if risk_tier == "high_risk":
        avg_spend = random.uniform(1000, 3000)
        if random.random() < 0.3:  # 30% chance of high amount
            amount = random.uniform(avg_spend * 5, avg_spend * 15)
        else:
            amount = random.uniform(50, avg_spend * 2)
    elif risk_tier == "elevated":
        avg_spend = random.uniform(800, 2500)
        if random.random() < 0.2:  # 20% chance of high amount
            amount = random.uniform(avg_spend * 3, avg_spend * 8)
        else:
            amount = random.uniform(30, avg_spend * 1.5)
    else:
        avg_spend = random.uniform(500, 2000)
        amount = random.uniform(10, avg_spend * 2)
    
    # Channel selection
    if MCC_CODES[mcc]["risk"] == "high":
        channel = "online"
    else:
        channel = random.choice(CHANNELS)
    
    # Flink state
    txn_count = random.randint(1, 10) if risk_tier == "high_risk" else random.randint(1, 3)
    decline_count = random.randint(0, 5) if risk_tier == "high_risk" else random.randint(0, 1)
    minutes_since = random.randint(1, 10) if txn_count > 3 else random.randint(30, 600)
    
    # Rules matched
    rules = []
    if amount > avg_spend * 5:
        rules.append("high_amount")
    if MCC_CODES[mcc]["risk"] == "high":
        rules.append("high_risk_mcc")
    if COUNTRIES[country]["risk"] == "high":
        rules.append("high_risk_country")
    if txn_count > 4:
        rules.append("velocity")
    if decline_count > 2:
        rules.append("decline_pattern")
    if amount < 5:
        rules.append("small_amount")
    
    return {
        "transaction_id": txn_id,
        "user_id": user_profile["user_id"],
        "card_last4": f"{random.randint(1000, 9999)}",
        "amount": round(amount, 2),
        "mcc": mcc,
        "merchant_country": country,
        "channel": channel,
        "timestamp": timestamp.isoformat() + "Z",
        "flink_state": {
            "avg_spend_1yr": round(avg_spend, 2),
            "txn_count_10min": txn_count,
            "decline_count_10min": decline_count,
            "minutes_since_last_txn": minutes_since,
            "rules_matched": rules
        }
    }


def create_user(user_data: Dict[str, Any]) -> bool:
    """Create a user via API"""
    try:
        response = requests.post(f"{API_URL}/users", json=user_data)
        return response.status_code == 200
    except:
        return False


def create_transaction(txn_data: Dict[str, Any]) -> bool:
    """Create a transaction via API"""
    try:
        response = requests.post(f"{API_URL}/transactions", json=txn_data)
        return response.status_code == 200
    except:
        return False


def main():
    print("=" * 50)
    print("Credit Fraud Detection Data Population")
    print("=" * 50)
    print()
    
    # Check server
    print("Checking if server is running...")
    if not check_server():
        print("✗ Server is not running on", API_URL)
        print("Please start the server with: ./start_server.sh")
        return
    print("✓ Server is running")
    print()
    
    # Generate users
    print("=" * 50)
    print(f"Creating {NUM_USERS} User Profiles")
    print("=" * 50)
    
    users = []
    user_counts = {tier: 0 for tier in RISK_TIERS.keys()}
    
    for i in range(1, NUM_USERS + 1):
        # Determine risk tier based on distribution
        rand = random.random()
        cumulative = 0
        risk_tier = "normal"
        for tier, prob in RISK_TIERS.items():
            cumulative += prob
            if rand <= cumulative:
                risk_tier = tier
                break
        
        user_id = f"user_{i:03d}"
        user_data = generate_user_profile(user_id, risk_tier)
        
        if create_user(user_data):
            users.append(user_data)
            user_counts[risk_tier] += 1
            if i % 10 == 0:
                print(f"Created {i}/{NUM_USERS} users...")
    
    print(f"✓ Created {len(users)} users")
    print(f"  - Normal: {user_counts['normal']}")
    print(f"  - Elevated: {user_counts['elevated']}")
    print(f"  - High Risk: {user_counts['high_risk']}")
    print()
    
    # Generate transactions
    print("=" * 50)
    print(f"Creating {NUM_TRANSACTIONS} Transactions")
    print("=" * 50)
    
    start_date = datetime.now() - timedelta(days=30)
    transactions_created = 0
    
    for i in range(1, NUM_TRANSACTIONS + 1):
        # Random user
        user = random.choice(users)
        
        # Random timestamp in last 30 days
        random_seconds = random.randint(0, 30 * 24 * 60 * 60)
        timestamp = start_date + timedelta(seconds=random_seconds)
        
        txn_id = f"txn_{i:06d}"
        txn_data = generate_transaction(txn_id, user, timestamp)
        
        if create_transaction(txn_data):
            transactions_created += 1
            if i % 50 == 0:
                print(f"Created {i}/{NUM_TRANSACTIONS} transactions...")
    
    print(f"✓ Created {transactions_created} transactions")
    print()
    
    # Summary
    print("=" * 50)
    print("Data Population Complete")
    print("=" * 50)
    print()
    print("Summary:")
    print(f"- Created {len(users)} user profiles")
    print(f"  - Normal: {user_counts['normal']} ({user_counts['normal']/len(users)*100:.1f}%)")
    print(f"  - Elevated: {user_counts['elevated']} ({user_counts['elevated']/len(users)*100:.1f}%)")
    print(f"  - High Risk: {user_counts['high_risk']} ({user_counts['high_risk']/len(users)*100:.1f}%)")
    print(f"- Created {transactions_created} transactions")
    print()
    print("You can now:")
    print(f"- View all users: curl {API_URL}/users")
    print(f"- View all transactions: curl {API_URL}/transactions")
    print(f"- Access API docs: {API_URL}/docs")
    print()


if __name__ == "__main__":
    main()

# Made with Bob