# Deploy MCP Server su AWS AgentCore

Guida per deployare un server MCP (Model Context Protocol) su AWS Bedrock AgentCore Runtime.

## Prerequisiti

- Python 3.10 o superiore
- Account AWS con credenziali configurate localmente
- Node.js e npm (per testing con MCP Inspector)

## Step 1: Installazione

Installa le dipendenze necessarie:

```bash
pip install -r requirements.txt
```

## Step 2: Test locale del server MCP

### Avvia il server

```bash
python my_mcp_server.py
```

Il server sarà disponibile su `http://localhost:8000/mcp`.

### Testa con il client locale

In un nuovo terminale, esegui:

```bash
python my_mcp_client.py
```

### Test con MCP Inspector (opzionale)

```bash
npx @modelcontextprotocol/inspector
```

- Apri il browser su `http://localhost:6274`
- Inserisci l'URL del server: `http://localhost:8000/mcp`
- Testa i tool disponibili dall'interfaccia

## Step 3: Deploy su AWS

### 1. Configura Cognito per l'autenticazione

Crea un file `setup_cognito.sh` e configura le variabili d'ambiente:

```bash
export REGION=us-west-2
export USERNAME=your_username
export PASSWORD=your_password
source setup_cognito.sh
```

Il script restituirà:
- **Discovery URL**: necessario per la configurazione
- **Client ID**: necessario per la configurazione
- **Bearer Token**: necessario per invocare il server deployato

### 2. Configura il deployment

```bash
agentcore configure -e my_mcp_server.py --protocol MCP
```

Durante il processo guidato:
- **Execution role**: fornisci un IAM role con i permessi appropriati
- **ECR**: premi Enter per auto-creazione
- **Dependency file**: verrà rilevato automaticamente
- **OAuth**: digita `yes` e fornisci Discovery URL e Client ID

### 3. Deploya su AWS

```bash
agentcore launch
```

Il comando:
1. Costruisce un container Docker
2. Pusha l'immagine su Amazon ECR
3. Crea un Amazon Bedrock AgentCore runtime
4. Deploya il server su AWS

Riceverai un ARN del runtime simile a:
```
arn:aws:bedrock-agentcore:us-west-2:accountId:runtime/my_mcp_server-xyz123
```

## Step 4: Test del server deployato

### Imposta le variabili d'ambiente

```bash
export AGENT_ARN="arn:aws:bedrock-agentcore:us-west-2:accountId:runtime/my_mcp_server-xyz123"
export BEARER_TOKEN="your_bearer_token"
```

### Crea e testa il client remoto

Crea un file `my_mcp_client_remote.py`:

```python
import asyncio
import os
import sys
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    agent_arn = os.getenv('AGENT_ARN')
    bearer_token = os.getenv('BEARER_TOKEN')
    
    if not agent_arn or not bearer_token:
        print("Error: AGENT_ARN or BEARER_TOKEN not set")
        sys.exit(1)
    
    encoded_arn = agent_arn.replace(':', '%3A').replace('/', '%2F')
    mcp_url = f"https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT"
    headers = {
        "authorization": f"Bearer {bearer_token}",
        "Content-Type": "application/json"
    }
    
    async with streamablehttp_client(mcp_url, headers, timeout=120, terminate_on_close=False) as (
        read_stream,
        write_stream,
        _,
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tool_result = await session.list_tools()
            print(tool_result)

asyncio.run(main())
```

Esegui:

```bash
python my_mcp_client_remote.py
```

### Test con MCP Inspector (remoto)

```bash
npx @modelcontextprotocol/inspector
```

Nell'interfaccia web:
- Seleziona "Streamable HTTP" come transport
- Inserisci l'endpoint URL (con ARN URL-encoded)
- Aggiungi il Bearer token nell'autenticazione
- Clicca "Connect"

## Tool disponibili

Il server MCP include tre tool di esempio:
- `add_numbers`: somma due numeri
- `multiply_numbers`: moltiplica due numeri
- `greet_user`: saluta un utente per nome

## Riferimenti

Questa guida è basata sulla documentazione ufficiale AWS: [Deploy MCP servers in AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-mcp.html)

## Risorse utili

- [Documentazione AWS Bedrock AgentCore MCP](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-mcp.html)
- [Sample repository ufficiale](https://github.com/awslabs/amazon-bedrock-agentcore-samples/tree/main/01-tutorials/01-AgentCore-runtime/02-hosting-MCP-server)
