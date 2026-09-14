<<<<<<< HEAD
# data-analysis-agentic-ai
=======
# DataPlatform AI — Agentic Data Analysis & Engineering Platform

An enterprise-grade platform where you describe what you want in natural language and the AI agent autonomously plans, executes tools, analyzes results, and delivers insights.

## ✨ Features

- **Agentic AI loop** — Claude/GPT-4 reasons, plans tool sequences, executes, observes, iterates
- **31 deterministic tools** — inspection, profiling, cleaning, transformation, statistics, visualization, SQL, export
- **Real-time streaming** — SSE-streamed agent activity with live tool execution feed
- **Multi-format ingestion** — CSV, Excel, JSON, Parquet
- **Data quality engine** — automated profiling, quality score (0-100), issue detection
- **DuckDB SQL** — read-only SQL execution with strict security validation
- **Interactive charts** — bar, line, scatter, histogram, heatmap, box plot (Recharts)
- **Auth & multi-tenancy** — JWT, refresh tokens, workspace isolation
- **Docker-ready** — one `docker-compose up` to run everything

## 🏗 Architecture

```
React (TypeScript) + Tailwind + Recharts
         ↓ SSE / REST
FastAPI (Python 3.12)
    ↓               ↓
AI Agent         Data Service
(Claude/GPT)     (Pandas/DuckDB)
    ↓
Tool Registry (31 tools)
    ↓
PostgreSQL + File Storage
```

## 🚀 Quick Start

### Docker (recommended)

```bash
cp .env.example .env
# Edit .env — set LLM_ANTHROPIC_API_KEY and SECURITY_SECRET_KEY
docker-compose up --build
```

Open http://localhost — register, create workspace, upload CSV, start chatting.

### Local Development

**Backend:**
```bash
cd backend
pip install -r requirements.txt "pydantic[email]"
cp .env.example .env  # set your keys
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install --legacy-peer-deps
npm run dev   # http://localhost:5173
```

**Database:** PostgreSQL running locally on port 5432 (or set DATABASE_URL).

## 📖 Example Prompts

```
"Analyze this sales data. Find the top performing products,
identify unusual patterns, and create visualizations."

"Clean the dataset — remove duplicates, fill missing values,
standardize the date column."

"Calculate monthly revenue growth and show me a trend chart."

"Find correlations between all numeric columns."

"Write SQL to get the top 10 customers by total spend."

"Profile this dataset and tell me what quality issues exist."
```

## 🔧 Environment Variables

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection | `postgresql+asyncpg://postgres:postgres@localhost:5432/dataplatform` |
| `LLM_PROVIDER` | `anthropic` or `openai` | `anthropic` |
| `LLM_ANTHROPIC_API_KEY` | Anthropic API key | — |
| `LLM_OPENAI_API_KEY` | OpenAI API key | — |
| `LLM_DEFAULT_MODEL` | Model name | `claude-sonnet-4-6` |
| `SECURITY_SECRET_KEY` | JWT secret | *change in prod* |
| `STORAGE_PATH` | Upload storage path | `/tmp/dataplatform/uploads` |
| `AGENT_MAX_ITERATIONS` | Max agent loop iterations | `15` |
| `AGENT_MAX_TOOL_CALLS` | Max tool calls per run | `30` |

## 🧩 Adding a New Tool

1. Create `backend/app/tools/your_category/my_tool.py`
2. Inherit from `Tool`, implement `name`, `description`, `input_schema`, `execute()`
3. Register in `backend/app/tools/registry_bootstrap.py`

```python
from app.agent.tool_registry import Tool

class MyTool(Tool):
    name = "my_tool"
    description = "Does something useful with data"
    input_schema = {
        "type": "object",
        "properties": { "dataset_id": {"type": "string"} },
        "required": ["dataset_id"]
    }
    async def execute(self, dataset_id: str) -> dict:
        df = get_dataset(dataset_id)
        return {"result": "..."}
```

## 🔒 Security

- JWT access + refresh tokens
- Dataset values treated as untrusted data (prompt injection protection)
- SQL validated as read-only before execution (no DROP/DELETE/ALTER/etc)
- Uploaded files validated by extension + size
- Database credentials never exposed to LLM

## 📁 Project Structure

```
dataplatform/
├── backend/
│   └── app/
│       ├── agent/         # LLM provider, tool registry, agent loop, state
│       ├── api/routes/    # auth, workspaces, datasets, chat
│       ├── core/          # config, security, logging, exceptions
│       ├── data/          # loaders, profilers
│       ├── database/      # ORM models, connections
│       ├── tools/         # 31 deterministic tools
│       └── schemas/       # Pydantic API schemas
└── frontend/
    └── src/
        ├── components/    # Chat, Charts, Datasets, Workspace panels
        ├── pages/         # Login, Workspace, Settings
        ├── stores/        # Zustand state (auth, workspace)
        ├── api/           # Axios client
        └── types/         # TypeScript interfaces
```

## 🗺 Roadmap

- [ ] Database connections (PostgreSQL/MySQL/SQLite browser)
- [ ] Pipeline builder (ETL DAG)
- [ ] Scheduled analyses
- [ ] Report PDF export
- [ ] Team collaboration
- [ ] MCP external tool integrations
- [ ] ML / feature engineering tools
- [ ] S3 / Google Drive connectors
>>>>>>> af46165 (full app)
