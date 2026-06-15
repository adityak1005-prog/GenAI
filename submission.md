# Week 1
## Learnings and Implementation- 
1. Understood the difference between API and SDK-
    API is how we send the request to the chatbot, SDK is how we easily manage APIs in a coding language
2. Learnt how to write good prompts to optimize behaviour-
    Change the effort to low/high, mention concise answers, add the role 
3. Learnt how to pass on context to a chatbot
    Append to an array in chatcompletions API, use Response_id in responses API, or use conversation API
4. Pythons OOPS-
    Simplified and structured the code, added a start_system to avoid recursion inside main_menu

## How to Run-
Add your OpenRouter key in a .env file with the var name OPENROUTER_API_KEY="Your key"
Run submissions/week_1/chatbot.py in the terminal and chat with the bot

# Week 2

## Dependencies-
httpx
mcp
openai
python-dotenv
requests
trafilatura
textual

## Setup-
pip install -r week_2/requirements.txt
save a .env file similar to .env.example with your API keys

## Files-
agent.py- main loop
server.py- local MCP server containing tools
.env- API keys

## Functionality-
Run agent.py. It uses openrouter SDK to call Deepseek flash LLM model. The chatbot built is a research assistant with the job to search and analyse research papers, answer specific queries and summarise research findings. On running the agent.py it redirects you to alphaxiv to sign in. After authentication the model remembers the token by saving it to week_2/.alphaxiv_tokens.json. 

## Models available-
deepseek/deepseek-v4-flash
qwen/qwen3-235b-a22b:free
x-ai/grok-3-mini-beta:free
meta-llama/llama-4-scout:free

## Tools available-
server.py-
web_fetch ['url']
save_research_note ['path','content]
web_search ['query','num_results'=5]

alphaxiv-
https://www.alphaxiv.org/docs/mcp

## Context window-
The model remembers the last 10 messages before summarising them into one single message. The main prompt, tool information, research topic and findings till now are preserved. Token limit for one call is 12000. The agent iterates 10 times to call tools before quitting it off. 