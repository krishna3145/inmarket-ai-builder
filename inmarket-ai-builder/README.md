# NewsBot — AI-Powered News Research Agent

An agentic web application that lets users research news through natural language. Built with a FastAPI MCP Server wrapping the NewsAPI, a LangChain agent backend with tool calling, and a clean chat frontend.

---

## Architecture

```
┌─────────────────┐     ┌──────────────────────┐     ┌─────────────────┐
│                 │     │                      │     │                 │
│   Frontend      │────▶│   LangChain Agent    │────▶│   MCP Server    │────▶ NewsAPI
│   (HTML/JS)     │     │   (FastAPI + GPT)    │     │   (FastAPI)     │
│   Port 3000     │     │   Port 8001          │     │   Port 8000     │
│                 │     │                      │     │                 │
└─────────────────┘     └──────────────────────┘     └─────────────────┘
```

**Why this architecture?**

- **MCP Server** acts as a clean abstraction layer over NewsAPI. The agent never calls NewsAPI directly — it calls tools exposed by the MCP Server. This means you can swap APIs without changing the agent logic.
- **LangChain Agent** decides which MCP tools to call based on the user's intent. It reasons over tool outputs and synthesizes a coherent response.
- **Frontend** is a pure HTML/JS single-file app — zero build step, easy to deploy anywhere.

---

## Prerequisites

- Python 3.11+
- Docker and Docker Compose (for containerized run)
- Free API keys:
  - [NewsAPI](https://newsapi.org/register) — free tier, 100 requests/day
  - [OpenAI](https://platform.openai.com/api-keys) — GPT-4o-mini, very low cost

---

## Quick Start (Docker — Recommended)

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/inmarket-ai-builder.git
cd inmarket-ai-builder

# 2. Copy and fill in your API keys
cp .env.example .env
# Edit .env with your NEWS_API_KEY and OPENAI_API_KEY

# 3. Start all services
docker-compose up --build

# 4. Open the app
open http://localhost:3000
```

---

## Manual Setup (Local Development)

### Step 1 — MCP Server

```bash
cd mcp-server
cp .env.example .env
# Add your NEWS_API_KEY to .env

pip install -r requirements.txt
uvicorn main:app --port 8000 --reload
```

Verify: http://localhost:8000/docs

### Step 2 — Agent

```bash
cd agent
cp .env.example .env
# Add your OPENAI_API_KEY to .env
# MCP_SERVER_URL=http://localhost:8000

pip install -r requirements.txt
uvicorn main:app --port 8001 --reload
```

Verify: http://localhost:8001/docs

### Step 3 — Frontend

```bash
cd frontend
# Open index.html directly in your browser
# Or serve with Python:
python -m http.server 3000
```

Open: http://localhost:3000

---

## MCP Server API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/news/top-headlines` | GET | Top headlines by query, category, country |
| `/news/search` | GET | Search all news by keyword |
| `/news/sources` | GET | List available news sources |

---

## LangChain Agent Tools

The agent has three tools mapped to MCP endpoints:

| Tool | When Used |
|---|---|
| `get_top_headlines` | User asks about current events, breaking news, what's happening today |
| `search_news` | User wants deep research on a specific topic, company, or person |
| `get_news_sources` | User asks about available media outlets |

---

## Example Queries

```
"What's happening in AI today?"
"Search for news about OpenAI this week"
"Give me the top 5 technology headlines"
"What's the latest news about the stock market?"
"Summarize today's health news"
"What are the top business stories right now?"
```

---

## Deployment (Production)

### Docker Compose (Single Server)
```bash
docker-compose up -d --build
```

### Kubernetes
Each service has its own Dockerfile. Deploy as separate Kubernetes Deployments with Services. Use Kubernetes Secrets for API keys — never ConfigMaps.

```yaml
# Example secret
kubectl create secret generic newsbot-secrets \
  --from-literal=NEWS_API_KEY=your_key \
  --from-literal=OPENAI_API_KEY=your_key
```

### Serverless (AWS Lambda / GCP Cloud Functions)
The MCP Server and Agent are both stateless FastAPI apps. They can be wrapped with Mangum (for AWS Lambda) or deployed as Cloud Run services on GCP.

---

## Security Notes

- API keys are loaded exclusively from environment variables via `python-dotenv`
- Keys are never logged, printed, or returned in API responses
- `.env` files are in `.gitignore` — only `.env.example` is committed
- CORS is configured on both backend services
- In production: use a secrets manager (AWS Secrets Manager, GCP Secret Manager)

---

## Project Structure

```
inmarket-ai-builder/
├── mcp-server/
│   ├── main.py              # FastAPI MCP wrapper for NewsAPI
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── agent/
│   ├── main.py              # LangChain agent with tool calling
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   └── index.html           # Single-file chat UI
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Documentation Philosophy

This project follows a **new-developer-in-30-minutes** documentation standard:

1. **README first** — everything needed to run the project is in the README. No tribal knowledge required.
2. **Inline docstrings** — every function and endpoint has a clear docstring explaining what it does and when to use it.
3. **Self-documenting API** — FastAPI auto-generates interactive docs at `/docs` for both services.
4. **`.env.example` files** — every service has an example env file with comments explaining each variable.
5. **Architecture diagram** — the README explains why the architecture is structured this way, not just what it is.

---

## Built With

- [NewsAPI](https://newsapi.org) — Real-time news data
- [FastAPI](https://fastapi.tiangolo.com) — MCP Server and Agent backend
- [LangChain](https://langchain.com) — LLM agent with tool calling
- [OpenAI GPT-4o-mini](https://openai.com) — Language model
- [Docker](https://docker.com) — Containerization
