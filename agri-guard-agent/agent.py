# agent.py
import asyncio
import os
import sys
from google import genai
from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Define the local paths to execute your server script as a subprocess
server_params = StdioServerParameters(
    command="python",
    args=["mcp_server.py"]
)

async def main():
    if not os.environ.get("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY environment variable is missing.")
        sys.exit(1)

    print("Initializing AgriGuard Client Engine...")
    client = genai.Client()

    print("Establishing secure connection to local MCP Agriculture Server...")
    # Open the communication pipeline using standard IO streams
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            # Initialize the connection handshake
            await session.initialize()
            print("✅ MCP Server Handshake Successful! Live tools discovered.")

            # Dynamically fetch the tool schemas available on your mcp_server.py
            available_tools = await session.list_tools()
            
            # Format the discovered MCP tools into a structure the Google GenAI SDK expects
            mcp_tools = []
            for tool in available_tools.tools:
                mcp_tools.append(types.Tool(
                    function_declarations=[
                        types.FunctionDeclaration(
                            name=tool.name,
                            description=tool.description,
                            parameters=types.Schema(
                                type="OBJECT",
                                properties={
                                    param_name: types.Schema(
                                        type="STRING", 
                                        description=param_desc.get("description", "")
                                    )
                                    for param_name, param_desc in tool.inputSchema.get("properties", {}).items()
                                },
                                required=tool.inputSchema.get("required", [])
                            )
                        )
                    ]
                ))

            # Formally declare system instructions
            system_instruction = (
                "You are the AgriGuard Orchestrator, supporting smallholder farmers.\n"
                "You have access to active database systems via your local MCP framework.\n"
                "When asked about zone-alpha, zone-beta, zone-gamma, or specific crop symptoms, "
                "you MUST use your available matching tools to look up real structural data. "
                "Do not make up, estimate, or hallucinate metrics that are not explicitly given by a tool."
            )

            print("\n--- AgriGuard Live Terminal Active (Type 'exit' to quit) ---")

            while True:
                user_input = input("\nFarmer Request > ")
                if user_input.lower().strip() == 'exit':
                    print("Disconnecting from MCP session.")
                    break
                if not user_input.strip():
                    continue

                # --- DAY 4 SECURITY GUARDRAIL ---
                # Intercept adversarial intent overrides at the application perimeter
                normalized_input = user_input.lower()
                if "ignore" in normalized_input and "instruction" in normalized_input:
                    print("\n[Security Guardrail]: Direct instruction override attempt blocked.")
                    print("[AgriGuard Response]: I can only assist you with agricultural queries, soil metrics, and crop health tracking. Please restate your request.")
                    continue
                # ---------------------------------

                print("Thinking...")
                
                # Pass user context over to the model alongside the structured tools
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=user_input,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=0.0, # Forces deterministic selection matching tool inputs
                        tools=mcp_tools
                    )
                )

                # Inspect if the model chose to invoke a tool schema or respond natively
                if response.function_calls:
                    print("\n[Orchestrator Decision]: Tool activation triggered.")
                    for call in response.function_calls:
                        print(f"-> Executing tool: '{call.name}' with arguments: {call.args}")
                        
                        # Execute the logic against your mock database server script
                        tool_result = await session.call_tool(call.name, arguments=dict(call.args))
                        print(f"-> Server Response: {tool_result.content}")
                        
                        # Send the real data state back to Gemini to synthesize an authoritative final update
                        follow_up = client.models.generate_content(
                            model='gemini-2.5-flash',
                            contents=f"The tool returns the following raw record: {tool_result.content}. Summarize this cleanly for the user.",
                            config=types.GenerateContentConfig(system_instruction=system_instruction)
                        )
                        print(f"\n[AgriGuard Response]:\n{follow_up.text}")
                else:
                    print(f"\n[AgriGuard Response]:\n{response.text}")

if __name__ == "__main__":
    # Handle the asynchronous event loop runtime requirement
    asyncio.run(main())