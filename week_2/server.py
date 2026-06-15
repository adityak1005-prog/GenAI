# server.py
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import requests
import trafilatura
import os
import asyncio
import json
SERPER_API_KEY=os.environ.get('SERPER_API_KEY')
app = Server("web-tools")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="web_fetch",
            description="Fetch the text content of a URL.",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "The URL to fetch"},
                },
                "required": ["url"],
            },
        ),
        Tool(
            name='save_research_note',
            description='Save the findings of the current research session in a notes/ folder with a proper name of the .txt file',
            inputSchema={
                'type':'object',
                'properties':{
                    'path':{'type':'string','description':'the path including file name to save the file'},
                    'content':{'type':'string','description':'the content to write in the file'},
                },
                'required':['path','content'],
            },
        ),
        Tool(
            name='web_search',
            description='Search the web. Returns a list of {title, link, snippet} dicts of the first n results',
            inputSchema={
                'type':'object',
                'properties':{
                    'query':{'type':'string','description':'query to web search for'},
                    'num_results':{'type':'integer','description':'number of results to be fetched, default =5'},
                },
                'required':['query'],
            },
        ),
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "web_fetch":
        url = arguments["url"]
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        text = trafilatura.extract(response.text, include_comments=False, include_tables=True)
        if text is not None and len(text)>4000:
            text=text[:4000]+'/n...Truncated'
        return [TextContent(type="text", text=text)]
    if name=='save_research_note':
        path=arguments['path']
        content=arguments['content']
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        try:
            with open(path,'w') as f:
                f.write(content)
                return [TextContent(type='text',text=json.dumps({'success':True,'path':path,'byteswritten':content.__sizeof__()}))]
        except Exception as e:
            return [TextContent(type='text',text=json.dumps({'error':e}))]
    if name=='web_search':
        query=arguments['query']
        num_results=arguments.get['num_results',5]
        response = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"},
            json={"q": query, "num": num_results},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        results = []
        for item in data.get("organic", []):
            results.append({
                "title": item.get("title", ""),
                "link": item.get("link", ""),
                "snippet": item.get("snippet", ""),
            })
        return [TextContent(type='text',text=json.dumps(results))]
    raise ValueError(f"Unknown tool: {name}")


async def main():
    async with stdio_server() as streams:
        await app.run(*streams, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())