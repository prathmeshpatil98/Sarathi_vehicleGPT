# Sarathi VehicleGPT 🏎️

Sarathi VehicleGPT is an enterprise-grade, multi-agent vehicle diagnostics, data ingestion, and semantic analysis platform. It leverages **LangChain**, **LangGraph**, **FastAPI**, **Streamlit**, and specialized AI agents to parse CAN telemetry data, isolate diagnostic trouble codes (DTCs), perform Root Cause Analysis (RCA), and search service manuals via Retrieval-Augmented Generation (RAG).

---

## 🏗️ System Architecture

```text
    +--------------------------------------------------------+
    |                 Streamlit Frontend (UI)                |
    |  - Login, Dashboard, Uploads, Signal Visuals, AI Chat  |
    +---------------------------+----------------------------+
                                |
                                | (HTTP/JSON API Requests)
                                v
    +--------------------------------------------------------+
    |                    FastAPI Backend                     |
    |  - Routers, Guards, JWT Auth, Database Sessions, CORS   |
    +-------+-------------------+--------------------+-------+
            |                   |                    |
            v                   v                    v
    +---------------+   +---------------+   +----------------+
    |  PostgreSQL   |   | Qdrant Vector |   |  Ollama Server |
    |  (SQL DB)     |   |   Store (RAG) |   |  (Llama 3 LLM) |
    | Telemetry,    |   | Documentation |   | LangGraph RCA, |
    | Logs, Reports |   | manual specs  |   | Insights Agent |
    +---------------+   +---------------+   +----------------+
```

---

## 🛠️ Components Breakdown

1. **FastAPI Backend Services**: Exposes secure API routers prefixed under `/api/v1` for authentication (`/auth`), file uploads (`/upload`), diagnostics (`/process`), database queries (`/query`), knowledge base chat (`/chat`), and reports (`/report`).
2. **Streamlit UI Portal**: Provides visual cards, checklists, logs, and interactive Plotly time-series charts to explore signal queries and chat with the AI Copilot.
3. **Multi-Agent LangGraph Workflow**: Coordinates the diagnostic pipeline across multiple nodes:
   - **Telemetry Crawler**: Extracts vehicle speed, RPM, coolant temperature, battery voltage, and brake signals from Postgres.
   - **Report Generator**: Evaluates thresholds and writes vehicle health reports.
   - **RCA Agent**: Isolates root causes of active fault codes based on anomalies and LLM confidence scoring.
   - **Vehicle Insights Agent**: Generates anti-hallucinatory executive summaries from telemetry datasets.
4. **Ingestion & CAN DBC Decoder**: Parses raw `.dbc` files to register frames/signals schemas, and reads telemetry logs (supporting CSV, JSON, ASC, BLF, Excel).
5. **RAG Vector Subsystem**: Embeds service manuals and repair guidelines into Qdrant using Ollama, executing semantic searches with citation matching.

---

## 📋 Environment Configuration

Create a `.env` file in the root directory matching the configuration template [.env.example](.env.example):

```ini
# PostgreSQL Connection
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=sarathi
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/sarathi

# Qdrant URL (Use localhost for local, qdrant for Docker)
QDRANT_URL=http://localhost:6333

# Ollama LLM Config (Use localhost for local, ollama for Docker)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:8b

# Credentials
TECH_USER=technician
TECH_PASSWORD_HASH=$2b$12$7TFldHNUk0GMY6r3nmC8CeesM8JDqoelCuP26RaVByHAEmp8YDnHq

# JWT Config
JWT_SECRET=sarathi-super-secret-key-2026
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Frontend Backend Server URL
BACKEND_URL=http://localhost:8000
```

---

## 🚀 Getting Started

### Option A: Local Development Run (Windows/Bash)

#### 1. Setup Prerequisites
Ensure you have **Python 3.10+** and **PostgreSQL** installed locally.
Ensure **Ollama** is active with the model downloaded:
```bash
ollama run llama3:8b
```

#### 2. Install Project Dependencies
Run pip package installations using `uv` (recommended) or pip:
```bash
# Using UV
uv pip install -e .

# Or using standard pip
pip install -e .
```

#### 3. Run Database Migrations
Locally apply DB schema migrations using Alembic from the `backend/` directory:
```bash
cd backend
alembic upgrade head
cd ..
```

#### 4. Launch Services
Start the FastAPI server:
```bash
# From root directory
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
In a new terminal window, launch the Streamlit frontend:
```bash
streamlit run frontend/app.py --server.port 8501
```

---

### Option B: Docker Compose Deployment (Production-Grade)

The entire application stack, including database dependencies, volumes mapping, networking, and migration scripts, is containerized.

#### 1. Verify Docker Config
Ensure your Docker service daemon is active. Validate your compose file:
```bash
docker compose config
```

#### 2. Spin Up Containers
Launch all services in detached mode:
```bash
docker compose up -build -d
```
Docker Compose will download/build, verify health states, apply migrations, and bind endpoints:
- **Streamlit Frontend**: http://localhost:8501
- **FastAPI API Documentation**: http://localhost:8000/docs
- **Qdrant Vector Console**: http://localhost:6333/dashboard

---

## 📡 Core API Endpoints

All protected endpoints require a JWT bearer token passed in the `Authorization` header (`Bearer <token>`).

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| **POST** | `/api/v1/auth/login` | JSON-based username/password login | No |
| **POST** | `/api/v1/auth/token` | OAuth2 compatible Swagger form login | No |
| **POST** | `/api/v1/upload/dbc` | Ingest frame schemas from a `.dbc` file | Yes |
| **POST** | `/api/v1/upload/telemetry` | Ingest vehicle logs (CSV, ASC, BLF, etc.) | Yes |
| **POST** | `/api/v1/process` | Trigger LangGraph diagnostics graph workflow | Yes |
| **POST** | `/api/v1/query` | Translate natural language query to SQL results | Yes |
| **POST** | `/api/v1/chat` | Chat with RAG database and obtain cited specs | Yes |
| **GET** | `/api/v1/report/{id}` | Fetch all reports logged for a vehicle ID | Yes |
| **POST** | `/api/v1/report/insights`| Analyze raw JSON dataset using Insights Agent | Yes |

---

## 🧪 Verification & Testing

Execute the complete backend test suite using pytest to verify agent logics, database connections, and RAG/RCA workflows:
```bash
python -m pytest
```
