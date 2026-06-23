"""
LLM Agent Backend
Uses OpenAI SDK directly with function calling - no LangChain dependency.
Clean, simple, works on Python 3.12 with zero conflicts.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import json
import httpx
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="News AI Agent",
    description="OpenAI function calling agent with MCP tool integration",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8000")

# ── Tool Definitions for OpenAI Function Calling ──────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_top_headlines",
            "description": "Fetch the latest top news headlines. Use when the user asks about current events, breaking news, or what is happening today.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Optional search keyword to filter headlines"
                    },
                    "category": {
                        "type": "string",
                        "description": "Category: technology, business, science, health, sports, entertainment",
                        "enum": ["technology", "business", "science", "health", "sports", "entertainment", ""]
                    },
                    "country": {
                        "type": "string",
                        "description": "Country code e.g. us, gb, au",
                        "default": "us"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_news",
            "description": "Search all news articles for a specific topic, company, person or event. Use for deep research on any subject.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query string"
                    },
                    "sort_by": {
                        "type": "string",
                        "description": "Sort by: relevancy, popularity, or publishedAt",
                        "default": "publishedAt"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_news_sources",
            "description": "Get list of available news sources. Use when user asks about media outlets.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Filter by category"
                    },
                    "country": {
                        "type": "string",
                        "description": "Filter by country code"
                    }
                },
                "required": []
            }
        }
    }
]

SYSTEM_PROMPT = """You are NewsBot, an intelligent news research assistant powered by real-time news data.

Your capabilities:
- Fetch the latest top headlines by topic, category, or country
- Search in-depth for any specific topic, company, person, or event
- List available news sources

When answering:
1. Always use the available tools to fetch real data - never make up news
2. Summarize key findings clearly
3. Include source names and dates for credibility
4. End with a brief insight or suggestion for further reading

Always be helpful, accurate, and grounded in the real news data you retrieve."""


# ── MCP Tool Executor ─────────────────────────────────────────────────────────

async def execute_tool(tool_name: str, tool_args: dict) -> str:
    """Execute a tool by calling the MCP server endpoint."""
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            if tool_name == "get_top_headlines":
                params = {"country": tool_args.get("country", "us"), "page_size": 5}
                if tool_args.get("query"):
                    params["query"] = tool_args["query"]
                if tool_args.get("category"):
                    params["category"] = tool_args["category"]
                response = await client.get(f"{MCP_SERVER_URL}/news/top-headlines", params=params)

            elif tool_name == "search_news":
                params = {
                    "query": tool_args["query"],
                    "sort_by": tool_args.get("sort_by", "publishedAt"),
                    "page_size": 5
                }
                response = await client.get(f"{MCP_SERVER_URL}/news/search", params=params)

            elif tool_name == "get_news_sources":
                params = {}
                if tool_args.get("category"):
                    params["category"] = tool_args["category"]
                if tool_args.get("country"):
                    params["country"] = tool_args["country"]
                response = await client.get(f"{MCP_SERVER_URL}/news/sources", params=params)

            else:
                return f"Unknown tool: {tool_name}"

            if response.status_code != 200:
                return f"MCP server error: {response.text}"

            data = response.json()

            # Format response
            if tool_name in ["get_top_headlines", "search_news"]:
                articles = data.get("articles", [])
                if not articles:
                    return "No articles found."
                result = f"Found {data.get('total_results', 0)} results:\n\n"
                for i, a in enumerate(articles, 1):
                    result += f"{i}. {a['title']}\n"
                    result += f"   Source: {a['source']} | {a['published_at']}\n"
                    if a.get('description'):
                        result += f"   {a['description']}\n"
                    result += f"   {a['url']}\n\n"
                return result

            elif tool_name == "get_news_sources":
                sources = data.get("sources", [])
                if not sources:
                    return "No sources found."
                result = f"Available sources ({len(sources)}):\n\n"
                for s in sources[:10]:
                    result += f"- {s['name']} ({s['category']}, {s['country']})\n"
                return result

        except Exception as e:
            return f"Error calling MCP server: {str(e)}. Make sure MCP server is running on port 8000."


# ── Agentic Loop ──────────────────────────────────────────────────────────────

async def run_agent(message: str) -> str:
    """
    Run the agentic loop:
    1. Send message to OpenAI with tool definitions
    2. If OpenAI calls a tool, execute it via MCP server
    3. Send tool result back to OpenAI
    4. Repeat until OpenAI gives a final text response
    """
    client = AsyncOpenAI(api_key=OPENAI_API_KEY)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message}
    ]

    max_iterations = 5
    iteration = 0

    while iteration < max_iterations:
        iteration += 1

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto"
        )

        response_message = response.choices[0].message

        # If no tool calls — we have final answer
        if not response_message.tool_calls:
            return response_message.content or "I could not generate a response."

        # Add assistant message with tool calls
        messages.append({
            "role": "assistant",
            "content": response_message.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                }
                for tc in response_message.tool_calls
            ]
        })

        # Execute each tool call
        for tool_call in response_message.tool_calls:
            tool_name = tool_call.function.name
            try:
                tool_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                tool_args = {}

            tool_result = await execute_tool(tool_name, tool_args)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

    return "I reached the maximum number of steps. Please try a simpler query."


# ── API Endpoints ─────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    chat_history: list = []


class ChatResponse(BaseModel):
    response: str


@app.get("/health")
async def health():
    return {"status": "ok", "service": "news-agent"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    api_key = OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="OPENAI_API_KEY not set"
        )
    try:
        response = await run_agent(request.message)
        return ChatResponse(response=response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))