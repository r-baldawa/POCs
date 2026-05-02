# Using Bob to create agents

### First you need to set up your .bob folder
create .bob/mcp.json, and add this to the JSON file:
```
{
    "mcpServers": {
        "ibm-wxo-docs": {
            "type": "streamable-http",
            "url": "https://developer.watson-orchestrate.ibm.com/mcp",
            "alwaysAllow": [
                "query_docs_filesystem_ibm_watsonx_orchestrate_adk",
                "search_ibm_watsonx_orchestrate_adk"
            ]
        }
    }
}
```

### Make sure you have a wxo orchestrate environment created and activated!!!
```bash
python -m venv venv
source venv/bin/activate
pip install --upgrade ibm_watsonx_orchestrate
orchestrate env activate <your environment name>
```

### Now you can prompt bob...

Prompt 1 (first in ask mode):
I want to create an agent on watsonx orchestrate. This agent is going to be used for credit card fraud detection. It needs to be able to get previous user transaction history, as well as risk scores related to country and MCC (merchant category code), then it needs to use that context to come up with a low, medium, or high risk for the incoming transaction. 
You need to create an agent that uses some tools. One tool needs to get the previous user transactions, the other needs to get information related to the country and MCC relating to the incoming transaction.

The agent needs to return low, medium, or high risk and give reasons for why it is a low, medium, or high risk.

Prompt 2 (in code mode):
Implement the code that was planned in the previous message.

Prompt 3 (in code mode):
create a script to automate the importing of tools and agents to my orchestrate instance.

# Considerations
I wouldn't recommend doing a live demonstration on Bob, it takes 10+ minutes to create everything fully. 

# What is included
All the agents and tools are located in the `fraud-detection-agent`. You can import them with
```bash
orchestrate agents import -f <agent.yaml>
orchestrate tools import -k python -f <tool.py>
```
Also consult the readme.md inside the `fraud-detection-agent` directory for more information.