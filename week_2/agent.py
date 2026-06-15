"""
ResearchBot: Week 2 Project Starter
======================================
This file currently makes a basic single-turn call to OpenRouter.
Your job is to evolve it into a full research agent with:
  - Web search and web fetch tools (using OpenAI SDK tool calling)
  - An agent loop that iterates until the model stops requesting tools
  - A Textual TUI with a chat panel and a tool activity log
  - Keyboard shortcuts: Ctrl+L (clear display), Ctrl+K (clear history), Ctrl+Q (quit),
    and at least one more of your choice

Start by getting this file working, then add tools, then add the TUI.
Don't try to build everything at once.
"""

import os
from openai import OpenAI
from dotenv import load_dotenv
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.auth import OAuthClientProvider, TokenStorage
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import OAuthClientInformationFull, OAuthClientMetadata, OAuthToken
import httpx
from urllib.parse import parse_qs, urlparse
import webbrowser
import asyncio
import json

##need to add TUI, write prompts, add alpha xiv server (gemini described how) - tools discover paper and get_paper_content, split panel TUI, error handling, submission.md
load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)
REDIRECT_URI = "http://localhost:8765/callback"
TOKEN_FILE = "week_2/.alphaxiv_tokens.json"
ALPHAXIV_URL = "https://api.alphaxiv.org/mcp/v1" 
# --- Token storage ---
# The MCP SDK calls these methods to persist OAuth tokens between runs.

class FileTokenStorage(TokenStorage):
    def __init__(self):
        self.tokens: OAuthToken | None = None
        self.client_info: OAuthClientInformationFull | None = None
        if os.path.exists(TOKEN_FILE):
            try:
                data = json.loads(open(TOKEN_FILE).read())
                if data.get("tokens"):
                    self.tokens = OAuthToken(**data["tokens"])
                if data.get("client_info"):
                    self.client_info = OAuthClientInformationFull(**data["client_info"])
            except Exception:
                pass

    def _save(self):
        data = {}
        if self.tokens:
            data["tokens"] = self.tokens.model_dump(mode="json")
        if self.client_info:
            data["client_info"] = self.client_info.model_dump(mode="json")
        open(TOKEN_FILE, "w").write(json.dumps(data, indent=2))

    async def get_tokens(self) -> OAuthToken | None: return self.tokens
    async def set_tokens(self, tokens: OAuthToken) -> None:
        self.tokens = tokens
        self._save()
    async def get_client_info(self) -> OAuthClientInformationFull | None: return self.client_info
    async def set_client_info(self, client_info: OAuthClientInformationFull) -> None:
        self.client_info = client_info
        self._save()

async def open_browser(auth_url: str) -> None:
    print(f"\n[System: Opening browser for AlphaXiv Login...]\nIf it doesn't open, click: {auth_url}\n")
    webbrowser.open(auth_url)

async def wait_for_callback() -> tuple[str, str | None]:
    from http.server import BaseHTTPRequestHandler, HTTPServer
    code = state = None

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            nonlocal code, state
            params = parse_qs(urlparse(self.path).query)
            code = params.get("code", [None])[0]
            state = params.get("state", [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Authorized. You can close this tab and return to the terminal.</h1>")
        def log_message(self, *args): pass 

    server = HTTPServer(("localhost", 8765), Handler)
    server.timeout = 120
    server.handle_request()
    server.server_close()
    if not code: raise RuntimeError("OAuth callback received no authorization code.")
    return code, state


class chatbot:
    def __init__(self,model="deepseek/deepseek-v4-flash"):
        self.model=model
        self.context="You are an expert academic research assistant. Your primary objective is to help the user discover, fetch, and analyze research papers within their specific domain, ultimately compiling a coherent summary of findings.\n Maintain a concise, formal, and objective academic tone. Use markdown formatting (bullet points, bold text) to make analysis easily readable. Focus on quality over quantity: Only analyze a limited number of the most highly relevant and recent papers. \n Use the discover_papers tool via keyword search to locate relevant academic literature. Never use web_search to find papers. Use the get_paper_content tool to retrieve the full text of identified papers. Use the answer_pdf_queries tool to interrogate specific papers and extract targeted answers or methodologies based on the user's focus. Use web_search and web_fetch only to answer highly specific, supplementary queries that are not covered in the papers. At the end of the research session, or when instructed by the user, use the save_research tool to write the synthesized findings to a file.\n Whenever the context window becomes too large you will be asked to summarise the chat... make sure to include only important information, like research topic, what key points have been noted till now, Omit all pleasantries and focus purely on retaining critical research context."
        self.last_used_tokens=0
        self.total_used_tokens=0
        self.n=0
        self.MAX_ITER=10
        asyncio.run(self.start_system())
        sys.exit()

    async def start_system(self):
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["week_2/server.py"],
        )
        storage = FileTokenStorage()
        if not storage.tokens:
            print("\n[System: No saved AlphaXiv login found. Starting OAuth...]")
        else:
            print("AlphaXiv login found proceeding")
        auth = OAuthClientProvider(
            server_url=ALPHAXIV_URL,
            client_metadata=OAuthClientMetadata(
                client_name="Research Agent",
                redirect_uris=[REDIRECT_URI],
                grant_types=["authorization_code", "refresh_token"],
                response_types=["code"],
                scope="read",
            ),
            storage=storage,
            redirect_handler=open_browser,
            callback_handler=wait_for_callback,
        )
        async with stdio_client(server_params) as (localread, localwrite):
            async with ClientSession(localread, localwrite) as self.localsession:
                await self.localsession.initialize()
                self.localtools_result = await self.localsession.list_tools()
                async with httpx.AsyncClient(auth=auth,follow_redirects=True,timeout=60) as http:
                    async with streamable_http_client(ALPHAXIV_URL,http_client=http) as (read,write,_):
                        async with ClientSession(read,write) as self.session:
                            await self.session.initialize()
                            self.alphatools_result= await self.session.list_tools()
                            self.openai_tools = []
                            self.tools_server={}
                            for tool in self.localtools_result.tools:
                                self.tools_server[tool.name]='local'
                                self.openai_tools.append({
                                    "type": "function",
                                    "function": {
                                        "name": tool.name,
                                        "description": tool.description,
                                        "parameters": tool.inputSchema,
                                    },
                                })
                            for tool_alpha in self.alphatools_result.tools:
                                self.tools_server[tool_alpha.name]='alpha'
                                self.openai_tools.append({
                                    "type": "function",
                                    "function": {
                                        "name": tool_alpha.name,
                                        "description": tool_alpha.description,
                                        "parameters": tool_alpha.inputSchema,
                                    },
                                })
                            while True:
                                action=self.main_menu()
                                if action=="run":
                                    self.messages=[
                                        {"role":"system","content":self.context}
                                    ]
                                    status=await self.run()
                                    if status=='exit':
                                        self.quit()
                                        return
                                elif action=="exit":
                                    self.quit()
                                    return

    def main_menu(self):
        print("Type 'chat' to start the chat.\nType 'exit' to quit the bot.\nType /reset to reset chat history.\nType 'back' to return to main menu")
        inireply=input("").strip().lower()
        if inireply=="chat":
            return "run"
        elif inireply=="exit":
            return "exit"
        elif inireply=="/reset":
            self.reset()
            return ""
        elif inireply=="back":
            return ""
        else:
            print("Invalid command")
            return "" 

    async def run(self):
        while True:
            self.message=input("USER: ")
            if self.message=="exit" or self.message=="quit":
                return 'exit'
            if self.message=="/reset":
                self.reset()
                continue
            if self.message=="/tokens":
                print("Tokens used in last message: ",self.last_used_tokens)
                print("Total tokens used: ",self.total_used_tokens)
                continue 
            if self.message=="back":
                break
            self.messages.append({"role":"user","content":self.message})
            self.n+=1
            for i in range(self.MAX_ITER):
                self.response=self.sendrequest()
                self.last_used_tokens=self.response.usage.total_tokens
                self.total_used_tokens+=self.last_used_tokens
                self.response_message=self.response.choices[0].message
                if not self.response_message.tool_calls:
                    self.reply=self.response_message.content
                    self.messages.append({"role":"assistant","content":self.reply})
                    print("ASSISTANT: ",self.reply)
                    if self.n==10 or self.last_used_tokens>120000:
                        self.summarise()
                    break
                else:
                    self.messages.append({'role':'assistant','content':self.response_message.content,'tool_calls':self.response_message.tool_calls})
                    for tool_call in self.response_message.tool_calls:
                        args = json.loads(tool_call.function.arguments)
                        print(f"\n[System: Model executing tool '{tool_call.function.name}' with args {args}...]")
                        if self.tools_server[tool_call.function.name]=='local':
                            result = await self.localsession.call_tool(tool_call.function.name, args)
                        if self.tools_server[tool_call.function.name]=='alpha':
                            result = await self.session.call_tool(tool_call.function.name, args)
                        content = result.content[0].text if result.content else ""
                        self.messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": content,
                        })
                        continue
            else:
                print("Hit iteration limit... summarising chat again")
                self.summarise()
            continue
        pass
    
    def sendrequest(self):
        return client.chat.completions.create(
            model="deepseek/deepseek-v4-flash",
            messages=self.messages,
            extra_body={"route":"fallback","models":["qwen/qwen3-235b-a22b:free","x-ai/grok-3-mini-beta:free","meta-llama/llama-4-scout:free"]},
            tools=self.openai_tools
            )
    
    def reset(self):
        self.messages=[
            {"role":"system","content":self.context}
        ]
        print("Chat history has been erased")
        self.n=0
        self.total_used_tokens=0
        pass

    def quit(self):
        self.messages=[
            {"role":"system","content":self.context}
        ]
        print("The chat has ended")
    
    def summarise(self):
        print("Reached chat limit. Compacting conversation history...")
        self.messages.append({"role":"user","content":"Summarise the chat history into a single text only and all important information and context needed in the conversation further"})
        self.response=self.sendrequest()
        self.n=1
        self.summary=self.response.choices[0].message.content
        self.messages=[{"role":"system","content":self.context},{"role":"system","content":f"Here is the chat till now summarised: {self.summary}"}]
        summary_tokens = self.response.usage.total_tokens
        self.last_used_tokens = summary_tokens
        self.total_used_tokens += summary_tokens
        pass
    

if __name__ == "__main__":
    chatbot()