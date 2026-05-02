# Credit Card Fraud Detection Agent

A watsonx Orchestrate agent that analyzes credit card transactions for fraud risk by evaluating transaction history, country risk scores, and merchant category code (MCC) risk patterns.

## Overview

This agent provides intelligent fraud detection by:
- Retrieving user transaction history to establish spending patterns
- Analyzing country and MCC risk scores
- Providing LOW, MEDIUM, or HIGH risk assessments with detailed reasoning

## Project Structure

```
fraud-detection-agent/
├── fraud_detection_agent.yaml    # Agent configuration
├── tools/
│   ├── get_user_transactions.py  # Tool to retrieve transaction history
│   └── get_risk_scores.py        # Tool to get country/MCC risk scores
├── deploy.sh                     # Deployment script (Linux/macOS)
├── deploy.bat                    # Deployment script (Windows)
├── .env.example                  # Environment variables template
└── README.md                     # This file
```

## Prerequisites

1. **IBM watsonx Orchestrate ADK** installed
   - Follow the [installation guide](https://developer.watson-orchestrate.ibm.com/getting_started/installation)

2. **Python 3.8+** with pip

3. **watsonx Orchestrate Developer Edition** or access to a watsonx Orchestrate environment

## Installation

### Quick Start (Automated Deployment)

The easiest way to deploy the agent is using the provided deployment scripts:

**Linux/macOS:**
```bash
cd fraud-detection-agent
./deploy.sh
```

**Windows:**
```cmd
cd fraud-detection-agent
deploy.bat
```

The script will:
1. Check for required dependencies
2. Import both tools
3. Import the agent
4. Verify the deployment

### Manual Installation

If you prefer to install manually:

#### 1. Install Dependencies

```bash
pip install ibm-watsonx-orchestrate
```

#### 2. Set Up Environment

Create a `.env` file from the template:

```bash
cp .env.example .env
```

Then edit `.env` with your credentials:

```bash
# For Groq (default model)
GROQ_API_KEY=your_groq_api_key

# OR for watsonx.ai
WATSONX_API_KEY=your_watsonx_api_key
WATSONX_PROJECT_ID=your_project_id

# OR for Orchestrate
ORCHESTRATE_API_KEY=your_orchestrate_api_key
ORCHESTRATE_INSTANCE_ID=your_instance_id
```

#### 3. Import Tools

Navigate to the project directory and import the tools:

```bash
cd fraud-detection-agent

# Import transaction history tool
orchestrate tools import -k python -f tools/get_user_transactions.py

# Import risk scores tool
orchestrate tools import -k python -f tools/get_risk_scores.py
```

#### 4. Import Agent

```bash
orchestrate agents import -f fraud_detection_agent.yaml
```

#### 5. Start Chat

```bash
orchestrate chat start
```

## Usage

### Example 1: Analyze a Low-Risk Transaction

```
User: Analyze this transaction:
- User ID: user_12345
- Amount: $45.99
- Country: US
- MCC: 5411
- Merchant: Walmart Grocery
```

**Expected Response:**
```
RISK LEVEL: LOW

REASONING:
- Country Risk: US (15/100 - LOW)
- MCC Risk: Grocery Stores (10/100 - LOW)
- Amount: $45.99 aligns with user's typical grocery spending ($45-78)
- Low-risk merchant category in low-risk country
- Consistent with recent transaction patterns

RECOMMENDATION: Approve transaction.
```

### Example 2: Analyze a High-Risk Transaction

```
User: Analyze this transaction:
- User ID: user_12345
- Amount: $2,500
- Country: RU
- MCC: 7995
- Merchant: Online Casino
```

**Expected Response:**
```
RISK LEVEL: HIGH

REASONING:
- Country Risk: Russia (75/100 - HIGH)
- MCC Risk: Gambling (85/100 - HIGH)
- Amount: $2,500 significantly exceeds user's typical spending ($28-156)
- High-risk merchant category combined with high-risk country
- No previous gambling transactions in history

RECOMMENDATION: Flag for manual review. Multiple high-risk indicators present.
```

### Example 3: Analyze a Medium-Risk Transaction

```
User: Analyze this transaction:
- User ID: user_12345
- Amount: $450
- Country: US
- MCC: 5732
- Merchant: Best Buy Electronics
```

**Expected Response:**
```
RISK LEVEL: MEDIUM

REASONING:
- Country Risk: US (15/100 - LOW)
- MCC Risk: Electronics Stores (35/100 - MEDIUM)
- Amount: $450 is 4.7x higher than user's typical spending ($28-156)
- Medium-risk merchant category with unusually high amount
- Previous electronics purchase was $95.50

RECOMMENDATION: Request additional verification (CVV, OTP).
```

## Customization

### Connecting to Real APIs

The tools currently use mock data. To connect to real APIs:

1. **Edit `tools/get_user_transactions.py`:**
   ```python
   import requests
   
   @tool(...)
   def get_user_transactions(user_id: str, limit: int = 10) -> List[Dict]:
       response = requests.get(
           f"https://your-api.com/users/{user_id}/transactions",
           params={"limit": limit},
           headers={"Authorization": f"Bearer {api_token}"}
       )
       return response.json()
   ```

2. **Edit `tools/get_risk_scores.py`:**
   ```python
   import requests
   
   @tool(...)
   def get_risk_scores(country: str, mcc: str) -> Dict:
       response = requests.get(
           f"https://your-risk-api.com/scores",
           params={"country": country, "mcc": mcc},
           headers={"Authorization": f"Bearer {api_token}"}
       )
       return response.json()
   ```

3. **Add authentication** using `expected_credentials`:
   ```python
   from ibm_watsonx_orchestrate.agent_builder.tools import tool, ExpectedCredentials, ConnectionType
   
   @tool(
       expected_credentials=[
           ExpectedCredentials(
               app_id="transaction_api",
               type=ConnectionType.BEARER_TOKEN
           )
       ]
   )
   def get_user_transactions(user_id: str, limit: int = 10) -> List[Dict]:
       from ibm_watsonx_orchestrate.run import connections
       conn = connections.bearer_token("transaction_api")
       token = conn.token
       # Use token in API call
   ```

### Adjusting Risk Thresholds

Edit the risk scoring logic in `tools/get_risk_scores.py`:

```python
# Modify country risk scores
country_risk_map = {
    "US": {"score": 15, "level": "low"},
    "CN": {"score": 48, "level": "medium"},
    # Add more countries...
}

# Modify MCC risk scores
mcc_categories = {
    "5411": {"name": "Grocery Stores", "score": 10, "level": "low"},
    "7995": {"name": "Gambling", "score": 85, "level": "high"},
    # Add more MCCs...
}

# Adjust weighting (currently 40% country, 60% MCC)
combined_score = int(country_data["score"] * 0.4 + mcc_data["score"] * 0.6)
```

### Modifying Agent Instructions

Edit `fraud_detection_agent.yaml` to change the agent's behavior:

```yaml
instructions: |
  # Add custom instructions here
  - Always request additional verification for amounts over $1000
  - Flag transactions from countries on sanctions list
  - Consider time-of-day patterns in analysis
```

## Risk Assessment Criteria

### LOW RISK (Score: 0-29)
- Transaction aligns with user patterns
- Low-risk country and MCC
- Amount within typical range
- No geographic anomalies

### MEDIUM RISK (Score: 30-59)
- One or two concerning factors
- Unusual location OR high amount OR risky MCC
- Slight deviation from patterns
- Requires additional verification

### HIGH RISK (Score: 60-100)
- Multiple red flags present
- Unusual location + high-risk MCC + high amount
- Significant deviation from patterns
- Requires manual review or decline

## Troubleshooting

### Import Errors

If you see import errors for `ibm_watsonx_orchestrate`:
```bash
pip install --upgrade ibm-watsonx-orchestrate
```

### Tool Not Found

If the agent can't find tools:
```bash
# List imported tools
orchestrate tools list

# Re-import if needed
orchestrate tools import -k python -f tools/get_user_transactions.py
orchestrate tools import -k python -f tools/get_risk_scores.py
```

### Agent Not Responding

Check your environment variables:
```bash
# Verify .env file exists and contains valid credentials
cat .env

# Test connection
orchestrate models list
```

## Testing

Test the agent with various scenarios:

```bash
# Start interactive chat
orchestrate chat start

# Or use quick evaluation
orchestrate quick-eval -a fraud_detection_agent -q "Analyze transaction: user_12345, $100, US, MCC 5411"
```

## Additional Resources

- [watsonx Orchestrate ADK Documentation](https://developer.watson-orchestrate.ibm.com/)
- [Agent Builder Tutorial](https://developer.watson-orchestrate.ibm.com/tutorials/tutorial_1_hello_world)
- [Python Tools Guide](https://developer.watson-orchestrate.ibm.com/tools/create_tool)
- [MCC Code Reference](https://www.citibank.com/tts/solutions/commercial-cards/assets/docs/govt/Merchant-Category-Codes.pdf)

## License

This project is provided as-is for demonstration purposes.

## Support

For issues with:
- **watsonx Orchestrate**: Contact IBM Support
- **This agent**: Open an issue in your repository