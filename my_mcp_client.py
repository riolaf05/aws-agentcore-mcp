# my_mcp_client.py

import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from dotenv import load_dotenv
from openai import AsyncOpenAI
load_dotenv(override=True)

async def main():
    mcp_url = "http://localhost:8000/mcp"
    
    # Prendi le credenziali OpenAI dalle variabili d'ambiente
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise ValueError("OPENAI_API_KEY non trovata nelle variabili d'ambiente")
    
    headers = {
        "Authorization": f"Bearer {openai_api_key}"
    }

    async with streamablehttp_client(mcp_url, headers, timeout=120, terminate_on_close=False) as (
        read_stream,
        write_stream,
        _,
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            
            # Lista i tool disponibili
            tool_result = await session.list_tools()
            print("Available tools:", tool_result)
            
            client = AsyncOpenAI(api_key=openai_api_key)
            
            # Prepara i tool per OpenAI
            tools = []
            for tool in tool_result.tools:
                tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                })
            
            # Chiedi la domanda all'utente
            query = input("\nInserisci la tua domanda: ")
            
            messages = [{"role": "user", "content": query}]
            
            # Chiama OpenAI
            response = await client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )
            
            # Gestisci le chiamate ai tool
            while response.choices[0].message.tool_calls:
                messages.append(response.choices[0].message)
                
                for tool_call in response.choices[0].message.tool_calls:
                    print(f"\nTool scelto: {tool_call.function.name}")
                    
                    # Esegui il tool tramite MCP
                    call_result = await session.call_tool(
                        name=tool_call.function.name,
                        arguments=eval(tool_call.function.arguments)
                    )
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(call_result.content)
                    })
                
                # Richiama OpenAI con i risultati
                response = await client.chat.completions.create(
                    model="gpt-4",
                    messages=messages,
                    tools=tools,
                    tool_choice="auto"
                )
            
            call_result = response.choices[0].message.content
            print("\nLLM response:", call_result)

asyncio.run(main())
