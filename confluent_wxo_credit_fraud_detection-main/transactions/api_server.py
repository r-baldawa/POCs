"""
FastAPI server for Credit Fraud Detection
Stores user profiles and transaction data locally on disk and provides REST API endpoints
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import json
import os
import uvicorn


app = FastAPI(
    title="Credit Fraud Detection API",
    description="API for managing credit card fraud detection user profiles and transactions",
    version="1.0.0"
)

# Enable CORS for all origins (needed for watsonx Orchestrate)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data storage file paths
USERS_STORAGE_FILE = "users.json"
TRANSACTIONS_STORAGE_FILE = "transactions.json"
LOGS_STORAGE_FILE = "logs.json"


# Pydantic models for Users
class UserProfile(BaseModel):
    risk_tier: str = Field(..., description="Risk tier: normal, elevated, or high_risk")
    total_flags: int = Field(0, description="Total number of flags")
    total_hard_flags: int = Field(0, description="Total hard flags")
    total_soft_flags: int = Field(0, description="Total soft flags")
    avg_risk_score: float = Field(0.0, description="Average risk score")
    last_flag_type: Optional[str] = Field(None, description="Last flag type: soft or hard")
    last_flag_score: Optional[int] = Field(None, description="Last flag score")
    countries_flagged: List[str] = Field(default_factory=list, description="List of flagged countries")
    mccs_flagged: List[str] = Field(default_factory=list, description="List of flagged MCCs")


class CreateUserRequest(BaseModel):
    user_id: str = Field(..., description="User ID")
    risk_tier: str = Field("normal", description="Risk tier")
    total_flags: int = Field(0, description="Total flags")
    total_hard_flags: int = Field(0, description="Total hard flags")
    total_soft_flags: int = Field(0, description="Total soft flags")
    avg_risk_score: float = Field(0.0, description="Average risk score")
    last_flag_type: Optional[str] = Field(None, description="Last flag type")
    last_flag_score: Optional[int] = Field(None, description="Last flag score")
    countries_flagged: List[str] = Field(default_factory=list, description="Flagged countries")
    mccs_flagged: List[str] = Field(default_factory=list, description="Flagged MCCs")


class UpdateUserRequest(BaseModel):
    risk_tier: Optional[str] = Field(None, description="Risk tier")
    total_flags: Optional[int] = Field(None, description="Total flags")
    total_hard_flags: Optional[int] = Field(None, description="Total hard flags")
    total_soft_flags: Optional[int] = Field(None, description="Total soft flags")
    avg_risk_score: Optional[float] = Field(None, description="Average risk score")
    last_flag_type: Optional[str] = Field(None, description="Last flag type")
    last_flag_score: Optional[int] = Field(None, description="Last flag score")
    countries_flagged: Optional[List[str]] = Field(None, description="Flagged countries")
    mccs_flagged: Optional[List[str]] = Field(None, description="Flagged MCCs")


# Pydantic models for Transactions
class FlinkState(BaseModel):
    avg_spend_1yr: float = Field(..., description="Average spend over 1 year")
    txn_count_10min: int = Field(..., description="Transaction count in last 10 minutes")
    decline_count_10min: int = Field(..., description="Decline count in last 10 minutes")
    minutes_since_last_txn: int = Field(..., description="Minutes since last transaction")
    rules_matched: List[str] = Field(..., description="Rules matched")


class Transaction(BaseModel):
    transaction_id: str = Field(..., description="Transaction ID")
    user_id: str = Field(..., description="User ID")
    card_last4: str = Field(..., description="Last 4 digits of card")
    amount: float = Field(..., description="Transaction amount")
    mcc: str = Field(..., description="Merchant Category Code")
    merchant_country: str = Field(..., description="Merchant country code")
    channel: str = Field(..., description="Transaction channel: POS, online, etc.")
    timestamp: str = Field(..., description="Transaction timestamp in ISO format")
    flink_state: FlinkState = Field(..., description="Flink state data")


class CreateTransactionRequest(BaseModel):
    transaction_id: str = Field(..., description="Transaction ID")
    user_id: str = Field(..., description="User ID")
    card_last4: str = Field(..., description="Last 4 digits of card")
    amount: float = Field(..., description="Transaction amount")
    mcc: str = Field(..., description="Merchant Category Code")
    merchant_country: str = Field(..., description="Merchant country code")
    channel: str = Field(..., description="Transaction channel")
    timestamp: str = Field(..., description="Transaction timestamp")
    flink_state: FlinkState = Field(..., description="Flink state data")


class UpdateTransactionRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="User ID")
    card_last4: Optional[str] = Field(None, description="Last 4 digits of card")
    amount: Optional[float] = Field(None, description="Transaction amount")
    mcc: Optional[str] = Field(None, description="Merchant Category Code")
    merchant_country: Optional[str] = Field(None, description="Merchant country code")
    channel: Optional[str] = Field(None, description="Transaction channel")
    timestamp: Optional[str] = Field(None, description="Transaction timestamp")
    flink_state: Optional[FlinkState] = Field(None, description="Flink state data")


# Pydantic model for Logs
class LogEntry(BaseModel):
    data: Any = Field(..., description="Log data to store (can be string, dict, list, etc.)")
    timestamp: Optional[str] = Field(None, description="Log timestamp (auto-generated if not provided)")


# Helper functions for Users
def load_users() -> Dict[str, Any]:
    """Load users from storage file."""
    if os.path.exists(USERS_STORAGE_FILE):
        with open(USERS_STORAGE_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_users(data: Dict[str, Any]) -> None:
    """Save users to storage file."""
    with open(USERS_STORAGE_FILE, 'w') as f:
        json.dump(data, f, indent=2)


# Helper functions for Transactions
def load_transactions() -> Dict[str, Any]:
    """Load transactions from storage file."""
    if os.path.exists(TRANSACTIONS_STORAGE_FILE):
        with open(TRANSACTIONS_STORAGE_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_transactions(data: Dict[str, Any]) -> None:
    """Save transactions to storage file."""
    with open(TRANSACTIONS_STORAGE_FILE, 'w') as f:
        json.dump(data, f, indent=2)


# Helper functions for Logs
def load_logs() -> List[Dict[str, Any]]:
    """Load logs from storage file."""
    if os.path.exists(LOGS_STORAGE_FILE):
        with open(LOGS_STORAGE_FILE, 'r') as f:
            return json.load(f)
    return []


def save_logs(data: List[Dict[str, Any]]) -> None:
    """Save logs to storage file."""
    with open(LOGS_STORAGE_FILE, 'w') as f:
        json.dump(data, f, indent=2)


# API Endpoints
@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Credit Fraud Detection API",
        "version": "1.0.0"
    }


# ==================== USER ENDPOINTS ====================

@app.post("/users")
async def create_user(request: CreateUserRequest):
    """Create a new user profile"""
    try:
        users = load_users()
        
        if request.user_id in users:
            raise HTTPException(status_code=400, detail=f"User {request.user_id} already exists")
        
        users[request.user_id] = {
            "risk_tier": request.risk_tier,
            "total_flags": request.total_flags,
            "total_hard_flags": request.total_hard_flags,
            "total_soft_flags": request.total_soft_flags,
            "avg_risk_score": request.avg_risk_score,
            "last_flag_type": request.last_flag_type,
            "last_flag_score": request.last_flag_score,
            "countries_flagged": request.countries_flagged,
            "mccs_flagged": request.mccs_flagged
        }
        
        save_users(users)
        
        return {
            "user_id": request.user_id,
            "user": users[request.user_id]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/users")
async def list_users(risk_tier: Optional[str] = None):
    """List all users, optionally filtered by risk tier"""
    users = load_users()
    
    if risk_tier:
        filtered_users = {
            user_id: user_data 
            for user_id, user_data in users.items() 
            if user_data.get("risk_tier") == risk_tier
        }
        return {
            "count": len(filtered_users),
            "users": filtered_users
        }
    
    return {
        "count": len(users),
        "users": users
    }


@app.get("/users/{user_id}")
async def get_user(user_id: str):
    """Get a specific user profile"""
    users = load_users()
    
    if user_id not in users:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    
    return {
        "user_id": user_id,
        "user": users[user_id]
    }


@app.put("/users/{user_id}")
async def update_user(user_id: str, request: UpdateUserRequest):
    """Update a user profile"""
    try:
        users = load_users()
        
        if user_id not in users:
            raise HTTPException(status_code=404, detail=f"User {user_id} not found")
        
        # Update only provided fields
        update_data = request.model_dump(exclude_unset=True)
        users[user_id].update(update_data)
        
        save_users(users)
        
        return {
            "user_id": user_id,
            "user": users[user_id]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/users/{user_id}")
async def delete_user(user_id: str):
    """Delete a user profile"""
    users = load_users()
    
    if user_id not in users:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    
    deleted_user = users.pop(user_id)
    save_users(users)
    
    return {
        "message": f"User {user_id} deleted",
        "deleted_user": deleted_user
    }


# ==================== TRANSACTION ENDPOINTS ====================

@app.post("/transactions")
async def create_transaction(request: CreateTransactionRequest):
    """Create a new transaction"""
    try:
        transactions = load_transactions()
        
        if request.transaction_id in transactions:
            raise HTTPException(
                status_code=400, 
                detail=f"Transaction {request.transaction_id} already exists"
            )
        
        transactions[request.transaction_id] = {
            "transaction_id": request.transaction_id,
            "user_id": request.user_id,
            "card_last4": request.card_last4,
            "amount": request.amount,
            "mcc": request.mcc,
            "merchant_country": request.merchant_country,
            "channel": request.channel,
            "timestamp": request.timestamp,
            "flink_state": request.flink_state.model_dump()
        }
        
        save_transactions(transactions)
        
        return {
            "transaction_id": request.transaction_id,
            "transaction": transactions[request.transaction_id]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/transactions")
async def list_transactions(
    user_id: Optional[str] = None,
    merchant_country: Optional[str] = None,
    mcc: Optional[str] = None
):
    """List all transactions, optionally filtered by user_id, country, or MCC"""
    transactions = load_transactions()
    
    filtered_transactions = transactions
    
    if user_id:
        filtered_transactions = {
            txn_id: txn_data 
            for txn_id, txn_data in filtered_transactions.items() 
            if txn_data.get("user_id") == user_id
        }
    
    if merchant_country:
        filtered_transactions = {
            txn_id: txn_data 
            for txn_id, txn_data in filtered_transactions.items() 
            if txn_data.get("merchant_country") == merchant_country
        }
    
    if mcc:
        filtered_transactions = {
            txn_id: txn_data 
            for txn_id, txn_data in filtered_transactions.items() 
            if txn_data.get("mcc") == mcc
        }
    
    return {
        "count": len(filtered_transactions),
        "transactions": filtered_transactions
    }


@app.get("/transactions/{transaction_id}")
async def get_transaction(transaction_id: str):
    """Get a specific transaction"""
    transactions = load_transactions()
    
    if transaction_id not in transactions:
        raise HTTPException(status_code=404, detail=f"Transaction {transaction_id} not found")
    
    return {
        "transaction_id": transaction_id,
        "transaction": transactions[transaction_id]
    }


@app.put("/transactions/{transaction_id}")
async def update_transaction(transaction_id: str, request: UpdateTransactionRequest):
    """Update a transaction"""
    try:
        transactions = load_transactions()
        
        if transaction_id not in transactions:
            raise HTTPException(status_code=404, detail=f"Transaction {transaction_id} not found")
        
        # Update only provided fields
        update_data = request.model_dump(exclude_unset=True)
        if "flink_state" in update_data and update_data["flink_state"]:
            update_data["flink_state"] = update_data["flink_state"]
        
        transactions[transaction_id].update(update_data)
        
        save_transactions(transactions)
        
        return {
            "transaction_id": transaction_id,
            "transaction": transactions[transaction_id]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/transactions/{transaction_id}")
async def delete_transaction(transaction_id: str):
    """Delete a transaction"""
    transactions = load_transactions()
    
    if transaction_id not in transactions:
        raise HTTPException(status_code=404, detail=f"Transaction {transaction_id} not found")
    
    deleted_transaction = transactions.pop(transaction_id)
    save_transactions(transactions)
    
    return {
        "message": f"Transaction {transaction_id} deleted",
        "deleted_transaction": deleted_transaction
    }


# ==================== LOG ENDPOINTS ====================

@app.post("/logs")
async def add_log(request: LogEntry):
    """Add a new log entry to logs.json"""
    try:
        logs = load_logs()
        
        # Auto-generate timestamp if not provided
        timestamp = request.timestamp if request.timestamp else datetime.utcnow().isoformat() + "Z"
        
        log_entry = {
            "timestamp": timestamp,
            "data": request.data
        }
        
        logs.append(log_entry)
        save_logs(logs)
        
        return {
            "message": "Log entry added successfully",
            "log_entry": log_entry,
            "total_logs": len(logs)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/logs")
async def get_logs(limit: Optional[int] = None):
    """Get all logs, optionally limited to the most recent N entries"""
    logs = load_logs()
    
    if limit and limit > 0:
        logs = logs[-limit:]
    
    return {
        "count": len(logs),
        "logs": logs
    }


@app.delete("/logs")
async def clear_logs():
    """Clear all logs"""
    save_logs([])
    
    return {
        "message": "All logs cleared successfully"
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)

# Made with Bob