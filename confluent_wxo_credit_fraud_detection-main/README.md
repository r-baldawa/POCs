# Confluent WXO Credit Fraud Detection

This repository contains the credit fraud detection system using Confluent and watsonx Orchestrate.

## Start Here

If you only read one section, read this one.

1. Create your env file:
   ```bash
   cp scripts/.env.example scripts/.env
   ```

2. Edit `scripts/.env` and set at minimum:
   ```bash
   WXO_API_KEY=your-api-key
   WXO_BASE_URL=https://your-instance.watsonx.ibm.com
   ```

3. Run the demo:
   ```bash
   ./start
   ```

4. Stop the running services:
   ```bash
   ./stop
   ```

5. Stop everything and clear local demo state:
   ```bash
   ./stop-n-clear
   ```

### What `./start` does

`./start` is the recommended entrypoint for this repository. It will:

- start the local Fraud API server
- optionally establish an ngrok tunnel if ngrok is installed
- reset `transactions/logs.json` to an empty array
- populate `transactions/users.json` and `transactions/transactions.json` if they are empty
- configure the watsonx Orchestrate environment
- configure fraud API / Gmail / ServiceNow connections
- import tools and agents
- deploy `transaction_research_agent`
- discover and save `FRAUD_BRAIN_AGENT_ID` into `scripts/.env`
- start the Confluent testcase ingestor UI if Kafka credentials are present

### Required vs optional credentials

Required for `./start`:
- `WXO_API_KEY`
- `WXO_BASE_URL`

Optional:
- Gmail credentials: enable email alerts
- ServiceNow credentials: enable incident creation
- Kafka credentials + `FRAUD_NOTIFICATION_EMAIL`: enable the Confluent testcase ingestor UI

## Table of Contents

- [Start Here](#start-here)
- [Overview](#overview)
- [Quick Start (Recommended)](#quick-start-recommended)
- [Prerequisites](#prerequisites)
- [Getting Credentials](#getting-credentials)
  - [Gmail Setup](#gmail-setup)
  - [ServiceNow Setup](#servicenow-setup)
- [API Server Setup](#api-server-setup)
- [Confluent Testcase Ingestor Setup](#confluent-testcase-ingestor-setup)
- [Project Structure](#project-structure)
- [Detailed Setup Instructions](#detailed-setup-instructions)
  - [Manual Environment Setup](#manual-environment-setup)
  - [Manual Credential Configuration](#manual-credential-configuration)
- [Teardown](#teardown)
- [License](#license)

---

## Overview

A real-time fraud detection system that leverages:
- **Confluent Kafka** for event streaming
- **WatsonX Orchestrate** for AI-powered decision making
- **Agentic workflows** for automated fraud response

---

## Quick Start (Recommended)

### 🚀 One-command setup with `./start`

This is the default and recommended path. Configure credentials once, then run a single command:

1. **Clone and navigate to the repository:**
   ```bash
   cd confluent_wxo_credit_fraud_detection
   ```

2. **Configure your credentials:**
   ```bash
   cd scripts
   cp .env.example .env
   # Edit .env with your credentials
   ```
   
   Add your credentials to `scripts/.env`:
   ```bash
   # watsonx Orchestrate (Required)
   WXO_API_KEY=your-api-key-here
   WXO_BASE_URL=https://your-instance.watsonx.ibm.com
   
   # Gmail (Optional - for email alerts)
   GMAIL_USER=your-email@gmail.com
   GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"

   # ServiceNow (Optional - for incident creation)
   SERVICENOW_URL=https://dev12345.service-now.com
   SERVICENOW_USERNAME=admin
   SERVICENOW_PASSWORD="your-password"

   # Confluent Kafka (Optional - only needed for testcase ingestor UI)
   KAFKA_BOOTSTRAP_SERVERS="pkc-xxxxx.us-east-1.aws.confluent.cloud:9092"
   KAFKA_API_KEY="your-kafka-api-key"
   KAFKA_API_SECRET="your-kafka-api-secret"
   FRAUD_NOTIFICATION_EMAIL="your-email@example.com"
   ```
   
   See [Getting Credentials](#getting-credentials) below for how to obtain these.

3. **Run the one-command setup:**
   ```bash
   cd ..  # Back to project root
   ./start
   ```
   
   That's it. This single command will:
   - ✅ Install watsonx Orchestrate ADK if needed
   - ✅ Start the Fraud API server
   - ✅ Start ngrok if available
   - ✅ Reset `transactions/logs.json` to `[]`
   - ✅ Populate `transactions/users.json` and `transactions/transactions.json` if empty
   - ✅ Configure watsonx Orchestrate environment
   - ✅ Configure all connections (Fraud API, Gmail, ServiceNow)
   - ✅ Import all fraud detection tools
   - ✅ Import and deploy AI agents
   - ✅ Save the deployed `transaction_research_agent` ID to `scripts/.env` as `FRAUD_BRAIN_AGENT_ID`
   - ✅ Start Confluent testcase ingestor UI if Kafka credentials are provided

   The demo will be fully running and ready to use.

4. **Stop the demo services:**
   ```bash
   ./stop
   ```

5. **Stop everything and clear local state:**
   ```bash
   ./stop-n-clear
   ```

**Note:** If you don't have Gmail or ServiceNow credentials, the core demo can still run, but the alerting / incident actions that depend on those connections may fail or be skipped depending on the use case.

**Note:** If you do not provide Kafka credentials, `./start` will skip the Confluent testcase ingestor UI.

---

### 📋 Advanced / manual setup (alternative)

Use this only if you want more control over individual steps than `./start` provides.

1. **Clone and navigate to the repository:**
   ```bash
   cd confluent_wxo_credit_fraud_detection
   ```

2. **Create and activate virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On macOS/Linux
   # or
   venv\Scripts\activate     # On Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cd scripts
   cp .env.example .env
   # Edit .env with your credentials
   ```
   
   Add your watsonx Orchestrate credentials and any optional Confluent credentials to `.env`:
   ```bash
   WXO_API_KEY=your-api-key-here
   WXO_BASE_URL=https://your-instance.watsonx.ibm.com
   KAFKA_BOOTSTRAP_SERVERS=pkc-xxxxx.us-east-1.aws.confluent.cloud:9092
   KAFKA_API_KEY=your-kafka-api-key
   KAFKA_API_SECRET=your-kafka-api-secret
   FRAUD_NOTIFICATION_EMAIL=customer@example.com
   ```
   
   `FRAUD_BRAIN_AGENT_ID` is auto-discovered by `./start`. If you skip `./start` and use only the manual flow, you may need to set it yourself for the Confluent ingestor.

5. **Start the API server FIRST:**
   ```bash
   ./start_server.sh
   ```
   Choose 'y' when prompted to expose via ngrok. **The ngrok URL will be automatically saved to `.env`**
   Keep this terminal running.

6. **Create the Confluent topics and run the Flink SQL:**
   ```text
   credit_card_transactions
   anomaly_alerts
   ```

   Then run `confluent/flink_sql/fraud_anomaly_alerts.sql` in your Confluent Flink workspace.

7. **Run the complete setup:**
   ```bash
   # In a second terminal:
   cd confluent_wxo_credit_fraud_detection/scripts
   ./setup_all.sh
   ```
   This will:
   - Load credentials from `scripts/.env`
   - Activate the watsonx Orchestrate environment
   - Create the fraud API connection with the ngrok URL
   - Configure Gmail and ServiceNow credentials
   - Import all tools and agents
   - Start the Confluent testcase ingestor UI in the background

   Open `http://127.0.0.1:8765`, choose a testcase from the dropdown, and click **Ingest Selected Use Case**.

**Important Notes:**
- ⚠️ **You must start the server BEFORE running setup_all.sh** to get the ngrok URL
- ⚠️ **When ngrok restarts**, simply run: `cd scripts && ./setup_fraud_api.sh`
  - This updates the fraud API connection with the new ngrok URL
  - **No need to re-import tools!** The connection is updated dynamically
- The ngrok URL is automatically saved to `scripts/.env`
- **Environment Variables:** The setup script will automatically load credentials from `scripts/.env` if present
  - `WXO_API_KEY` - Your watsonx Orchestrate API key
  - `WXO_BASE_URL` - Your watsonx Orchestrate instance URL
  - `FRAUD_API_URL` - Fraud detection API URL (auto-populated by start_server.sh)
  - `GMAIL_USER` and `GMAIL_APP_PASSWORD` - Gmail credentials
  - `SERVICENOW_URL`, `SERVICENOW_USERNAME`, `SERVICENOW_PASSWORD` - ServiceNow credentials
- **Confluent Variables:** The ingestor UI loads credentials from `scripts/.env` when started by `./start` or `setup_all.sh`
  - `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_API_KEY`, `KAFKA_API_SECRET` - Confluent Cloud Kafka credentials
  - `FRAUD_BRAIN_AGENT_ID` - watsonx Orchestrate fraud brain agent ID
  - `FRAUD_NOTIFICATION_EMAIL` - customer email added to each alert payload
- You'll need Gmail and ServiceNow credentials ready. See [Getting Credentials](#getting-credentials) below.

---

## Prerequisites

- Python 3.9 or higher
- pip3
- Access to a watsonx Orchestrate instance with API key
- Gmail account with app password (see [Gmail Setup](#gmail-setup))
- ServiceNow developer account (see [ServiceNow Setup](#servicenow-setup))
- (Optional) ngrok for exposing the API publicly

### Getting Your watsonx Orchestrate API Key

1. Log in to your watsonx Orchestrate instance
2. Navigate to **Profile & Settings** → **API Keys**
3. Click **Generate API Key** and copy it
4. Save this key - you'll need it for the `WXO_API_KEY` environment variable

---

## Getting Credentials

Before running the setup scripts, you'll need credentials for Gmail and ServiceNow. Follow these guides to obtain them:

### Gmail Setup

Gmail is used by the [`send_email_alert.py`](tools/send_email_alert.py) tool to send fraud alert notifications.

#### Get Your Gmail App Password

1. **Enable 2-Step Verification:**
   - Go to your [Google Account](https://myaccount.google.com/)
   - Select **Security**
   - Under "Signing in to Google," enable **2-Step Verification** if not already enabled

2. **Create App Password:**
   - Go to [App Passwords](https://myaccount.google.com/apppasswords)
   - Enter a name (e.g., "Watson Orchestrate")
   - Click **Create** and copy the 16-character password

   ![Google App Password](screencaps/google-app-password.png)

3. **Save these credentials:**
   - Gmail email address
   - 16-character app password

### ServiceNow Setup

ServiceNow is used by the [`raise_servicenow_request.py`](tools/raise_servicenow_request.py) tool to create incidents for high-risk transactions.

#### Create Developer Account and Instance

1. **Sign up:**
   - Go to [developer.servicenow.com](https://developer.servicenow.com/)
   - Click "Sign Up and Start Building"
   - Complete registration and verify your email

2. **Request Instance:**
   - Log in and click "Request Instance"
   - Select **Australia** (latest release as of 2026)
   - Click "Request"

3. **Get Credentials:**
   - Click "Manage Instance" or go to [Manage Instance Page](https://developer.servicenow.com/dev.do#!/manage-instance)
   
   ![ServiceNow Developer Instance](screencaps/servicenow-dev-instance.png)

4. **Save these credentials:**
   - Instance URL
   - User name
   - Current password

5. **View Created Incidents:**
   - After the fraud detection system creates incidents, view them at:
   - `https://YOUR-INSTANCE.service-now.com/now/nav/ui/classic/params/target/incident_list`
   - Replace `YOUR-INSTANCE` with your instance ID (e.g., `dev12345`)
   - Or navigate to **Incident** → **All** in your ServiceNow instance

---

## API Server Setup

The fraud detection tools communicate with a local API server that stores user profiles and transaction data.

### Starting the API Server

1. **Start the server:**
   ```bash
   cd scripts
   ./start_server.sh
   ```

2. **Choose deployment option:**
   - **Local only**: Server runs on `http://localhost:8001`
   - **With ngrok** (recommended for watsonx Orchestrate): Choose 'y' to expose via ngrok

### Configuring the API URL

The fraud detection tools use a **key-value connection** in watsonx Orchestrate to store the API URL. This means:

- ✅ **No code changes needed** when ngrok restarts
- ✅ **Update once** in Orchestrate, applies to all tools
- ✅ **Automatic setup** via `setup_fraud_api.sh`

**To update the API URL after ngrok restarts:**
```bash
cd scripts
./setup_fraud_api.sh
```

The script will:
1. Read the current `FRAUD_API_URL` from `.env` (auto-updated by `start_server.sh`)
2. Update the `fraud-api-config` connection in watsonx Orchestrate
3. No tool re-import required!

**Manual update in Orchestrate:**
1. Go to **Connections** in watsonx Orchestrate
2. Find `fraud-api-config`
3. Update the `FRAUD_API_URL` value

### Testing the API

```bash
cd scripts
./test_api.sh
```

### Stopping the Server

```bash
cd scripts
./stop_server.sh
```

Or press `Ctrl+C` in the server terminal.

---

## Confluent Testcase Ingestor Setup

The `confluent/` directory contains the local testcase ingestor used for the streaming fraud demo. It lets a presenter choose one of the eight testcase datasets, publish only that dataset's `transactions` array to Confluent Kafka, and route each candidate Flink alert to the configured watsonx Orchestrate fraud brain agent.

This ingestor is separate from the watsonx Orchestrate agent/tool import flow above. The router sends one alert JSON object at a time to the agent ID configured in `FRAUD_BRAIN_AGENT_ID`.

### Files

```bash
confluent/
├── fraud_demo_ui.py                  # Local browser UI for selecting and ingesting a testcase
├── ingest_transactions.py            # Publishes selected testcase transactions to Kafka
├── fraud_alert_router.py             # Consumes anomaly_alerts and sends single JSON alerts to WXO
├── .env.example                      # Optional standalone Confluent/UI/router environment variables
├── flink_sql/
│   └── fraud_anomaly_alerts.sql      # Flink SQL statement for candidate alerts
├── testcase_data/
│   ├── uc1.json ... uc8.json         # Testcase datasets; each has a transactions array
│   └── users.json                    # User profile context for the broader fraud demo
```

### Configure Confluent Environment

From the repository root:

```bash
cd scripts
cp .env.example .env
```

Edit `scripts/.env` with your Confluent Cloud credentials:

```bash
KAFKA_BOOTSTRAP_SERVERS=pkc-xxxxx.us-east-1.aws.confluent.cloud:9092
KAFKA_API_KEY=your-kafka-api-key
KAFKA_API_SECRET=your-kafka-api-secret
KAFKA_TOPIC_TRANSACTIONS=credit_card_transactions
FRAUD_ALERT_TOPIC=anomaly_alerts
WXO_API_KEY=your-watsonx-orchestrate-api-key
WXO_BASE_URL=https://your-instance.watsonx.ibm.com
FRAUD_BRAIN_AGENT_ID=your-fraud-brain-agent-id
FRAUD_NOTIFICATION_EMAIL=customer@example.com
```

The UI and router settings can usually stay at their defaults:

```bash
FRAUD_INGEST_UI_PORT=8765
FRAUD_DEMO_AUTO_START_ROUTER=true
FRAUD_ALERT_BATCH_SIZE=1
FRAUD_ALERT_DEDUPE_BY_TRANSACTION_ID=true
```

### Start the Ingestor UI

The recommended path is to let `./start` start the ingestor UI automatically when Kafka credentials are present. To start only the ingestor UI manually:

```bash
cd scripts
./start_confluent_ingestor.sh
```

To stop it:

```bash
cd scripts
./stop_confluent_ingestor.sh
```

Open:

```text
http://127.0.0.1:8765
```

Choose a testcase from the dropdown and click **Ingest Selected Use Case**. The UI publishes only the selected `ucN.json` file's `transactions` array to Kafka.

### Agent Routing

The router starts automatically with the UI when `FRAUD_DEMO_AUTO_START_ROUTER=true`. Each candidate alert from `anomaly_alerts` is sent to the configured fraud brain agent as a single JSON object. Before sending, the router adds an `email` field from `FRAUD_NOTIFICATION_EMAIL` so the agent can trigger customer notification tools.

For debugging only, you can set `FRAUD_ALERT_DRY_RUN=true` to log router activity without calling the agent.

---

## Project Structure

```
confluent_wxo_credit_fraud_detection/
├── start                          # Recommended one-command startup
├── stop                           # Stop running local demo services
├── stop-n-clear                   # Stop services, teardown remote resources, clear local state
├── venv/                          # Shared virtual environment (created automatically if needed)
├── requirements.txt               # Python dependencies
├── README.md
├── agents/                        # Agent configuration files
│   ├── hard_agent.yaml
│   ├── soft_agent.yaml
│   ├── remedial_action_agent.yaml
│   └── transaction_research.yaml
├── confluent/                     # Local Confluent testcase ingestor
│   ├── fraud_demo_ui.py
│   ├── ingest_transactions.py
│   ├── fraud_alert_router.py
│   ├── .env.example
│   ├── flink_sql/
│   │   └── fraud_anomaly_alerts.sql
│   ├── testcase_data/
│   │   ├── uc1.json ... uc8.json
│   │   └── users.json
├── tools/                         # Fraud detection tools
│   ├── fraud_tools.py             # Main fraud detection tools (check_watchlist, get_user_history)
│   ├── freeze_card.py
│   ├── raise_servicenow_request.py
│   ├── send_banking_app_notification.py
│   └── send_email_alert.py
├── transactions/                  # API server and local data storage
│   ├── api_server.py              # FastAPI server for user/transaction data
│   ├── users.json                 # User profile storage
│   ├── transactions.json          # Transaction data storage
│   ├── logs.json                  # Local log storage (reset by ./start)
│   └── populate_data.py           # Demo data seeding script
└── scripts/                       # Utility scripts
    ├── .env.example               # Example environment variables
    ├── .env                       # Your environment variables (create from .env.example)
    ├── setup_all.sh               # Manual combined setup helper
    ├── setup_environment.sh       # Install watsonx Orchestrate ADK
    ├── setup_fraud_api.sh         # Configure fraud API connection
    ├── setup_credentials.sh       # Configure credentials
    ├── setup_gmail.sh
    ├── setup_servicenow.sh
    ├── import_tools.sh            # Import tools to watsonx Orchestrate
    ├── import_agents.sh           # Import agents to watsonx Orchestrate
    ├── start_server.sh            # Start API server (with optional ngrok)
    ├── stop_server.sh             # Stop API server
    ├── start_confluent_ingestor.sh # Start Confluent testcase ingestor UI
    ├── stop_confluent_ingestor.sh  # Stop Confluent testcase ingestor UI
    ├── test_api.sh                # Test API endpoints
    ├── teardown_all.sh            # Remove all imported resources
    ├── teardown_agents.sh         # Remove agents
    ├── teardown_tools.sh          # Remove tools
    ├── teardown_fraud_api.sh      # Remove fraud API connection
    └── teardown_credentials.sh    # Remove credentials
```

## Detailed Setup Instructions

If you prefer manual setup or need more control over the process, follow these detailed instructions.

### Environment Variables Configuration

Create a `.env` file in the `scripts/` directory with your credentials:

```bash
cd scripts
cp .env.example .env
```

Edit `.env` with your actual credentials:

```bash
# watsonx Orchestrate
WXO_API_KEY=your-api-key-here
WXO_BASE_URL=https://your-instance.watsonx.ibm.com

# Gmail (for email alerts)
GMAIL_USER=your-email@gmail.com
GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"

# ServiceNow (for incident creation)
SERVICENOW_URL=https://dev12345.service-now.com
SERVICENOW_USERNAME=admin
SERVICENOW_PASSWORD="your-password"

# API Server (auto-populated by start_server.sh)
FRAUD_API_URL=https://your-ngrok-url.ngrok-free.app
```

**Note:** The `FRAUD_API_URL` is automatically updated when you run `start_server.sh` with ngrok.

### Manual Environment Setup

1. **Install watsonx Orchestrate ADK:**
   ```bash
   cd scripts
   ./setup_environment.sh
   ```
   
   This installs the `ibm-watsonx-orchestrate` package and configures your environment.

2. **Individual setup steps:**
   
   **Configure credentials (choose one):**
   ```bash
   ./setup_credentials.sh    # Both Gmail and ServiceNow
   ./setup_gmail.sh          # Gmail only
   ./setup_servicenow.sh     # ServiceNow only
   ```
   
   **Import tools and agents:**
   ```bash
   ./import_tools.sh
   ./import_agents.sh
   ```

### Using Environment Variables

All setup scripts automatically load variables from `scripts/.env` if the file exists:

- `setup_all.sh` - Loads WXO, fraud API, credential, and Confluent ingestor variables
- `setup_fraud_api.sh` - Loads `FRAUD_API_URL` for fraud API connection
- `setup_gmail.sh` - Loads `GMAIL_USER` and `GMAIL_APP_PASSWORD`
- `setup_servicenow.sh` - Loads `SERVICENOW_URL`, `SERVICENOW_USERNAME`, and `SERVICENOW_PASSWORD`
- `start_confluent_ingestor.sh` - Loads Kafka credentials, testcase ingestor settings, `FRAUD_BRAIN_AGENT_ID`, and `FRAUD_NOTIFICATION_EMAIL`

If environment variables are not set, the scripts will prompt you for the required information.

### Fraud API Connection

The fraud detection tools (`check_watchlist` and `get_user_history`) use a **key-value connection** named `fraud-api-config` to access the API URL. This provides several advantages:

**Benefits:**
- No code changes when ngrok URL changes
- Update connection once, applies to all tools
- Consistent with other credential patterns
- Easy environment switching (dev/staging/prod)

**Setup:**
```bash
cd scripts
./setup_fraud_api.sh
```

**Update after ngrok restart:**
```bash
cd scripts
./start_server.sh  # Get new ngrok URL (saved to .env)
./setup_fraud_api.sh  # Update connection with new URL
```

**Connection details:**
- **Connection ID**: `fraud-api-config`
- **Type**: Key-Value
- **Credentials**: Team credentials
- **Key**: `FRAUD_API_URL`
- **Value**: Your API URL (e.g., `https://your-ngrok-url.ngrok-free.app`)

### Manual Credential Configuration

If you prefer to configure credentials manually in watsonx Orchestrate:

#### Gmail Manual Configuration

1. Open watsonx Orchestrate and navigate to **Connections**
2. Click **Add connection**
3. Set **Connection ID** to `gmail-credentials`
4. Choose **Key-Value** for **Authentication type**
5. Select **Team credentials** for **Credential type**
6. Add key-value pairs:
   - Key: `GMAIL_USER`, Value: Your Gmail email
   - Key: `GMAIL_APP_PASSWORD`, Value: Your 16-character app password

#### ServiceNow Manual Configuration

1. Open watsonx Orchestrate and navigate to **Connections**
2. Click **Add connection**
3. Set **Connection ID** to `service-now`
4. Choose **Basic Auth** for **Authentication type**
5. Enter your ServiceNow **Instance URL** in the **Server URL** field
6. Select **Team credentials** for **Credential type**
7. Enter your ServiceNow **User name** and **Current password**

**Viewing Created Incidents:**
After incidents are created by the `raise_servicenow_request` tool, you can view them in your ServiceNow instance:
- Navigate to: `https://YOUR-INSTANCE.service-now.com/now/nav/ui/classic/params/target/incident_list`
- Or go to **Incident** → **All** in the ServiceNow navigation menu

---

## Teardown

Most users should use the root-level scripts:

```bash
# Stop local services only
./stop

# Stop services, teardown imported resources, clear local data, and remove FRAUD_BRAIN_AGENT_ID from scripts/.env
./stop-n-clear
```

Advanced teardown scripts are also available under `scripts/`:

```bash
cd scripts

./teardown_all.sh
./teardown_agents.sh
./teardown_tools.sh
./teardown_credentials.sh
```

---

## License

IBM Internal Use Only
