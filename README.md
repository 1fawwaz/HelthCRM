# AI-First CRM – HCP Module

An AI-first pharmaceutical Customer Relationship Management (CRM) "Log Interaction" experience. Instead of forcing field representatives to manually click through tedious forms, they describe meeting details in natural language. A LangGraph agent powered by Groq parses the unstructured notes, extracts schema-compliant JSON data, automatically populates the form fields, tracks conversational edits, queries historical interactions, schedules follow-ups, and generates tailored sales strategy insights—all persisted to a PostgreSQL database with a strict audit log.

---

## 2. Project Overview

### What it is
The **AI-First CRM – HCP Module** is a modern, high-performance web application designed for pharmaceutical field representatives. It features a dual-mode interaction panel: a traditional, reactive web form on the left, and a context-aware conversational AI assistant panel on the right.

### Who uses it
Pharma field sales representatives who meet face-to-face or virtually with Healthcare Professionals (HCPs) (doctors, pharmacists, clinical directors) to present medical products, share samples, distribute brochures, and handle follow-up schedules.

### Problem it solves
Field reps spend too much time on manual data entry after meeting busy physicians. Traditional CRMs are slow, non-intuitive, and require filling out complex forms. This leads to missing fields, poor notes, delayed follow-ups, and lost sales opportunities. 

### The AI-First Approach
By utilizing a state-of-the-art **LangGraph StateGraph** architecture:
* **Natural Language Entry**: A representative can enter a quick note like: *"Met Dr. Anjali Sharma today at City General, discussed Cardiozen XR for 30 minutes, left 5 samples, very positive but mentioned Vascunorm. Follow up in two weeks."*
* **Real-time Autofill**: The assistant extracts all data points, matches the doctor, and patches the reactive UI form in real-time.
* **Conversational Refinement**: Reps can converse with the agent to edit fields (e.g., *"Actually the meeting was 45 minutes, not 30"*) before finalizing the records.
* **Intelligent Tool Selection**: The agent intelligently routes requests (history lookup, follow-ups, strategy insights) to dedicated local tools.

---

## 3. Features

* **AI Chat Assistant**: Multiturn, context-aware assistant panel powered by Groq and LangGraph, offering real-time form autofill and intent classification.
* **Structured Form**: Reactive form built with React Hook Form, dynamically populated by the AI's extraction payload.
* **LangGraph Agent**: State machine orchestration that manages context, invokes tools, validates extractions, and generates user-facing responses.
* **Groq Integration**: Fast inference leveraging `gemma2-9b-it` (primary model) and `llama-3.3-70b-versatile` (fallback model).
* **PostgreSQL Database**: Solid relational storage for HCP profiles, interactions, audit histories, and message histories.
* **FastAPI Server**: Lightweight, high-performance REST API with automated OpenAPI/Swagger documentation.
* **Redux State Management**: Centralized frontend store holding interaction drafts, chat sessions, UI states, and lookup registers.
* **Follow-up Management**: Intelligent parsing of follow-up timelines, syncs with interaction records, and surfaces overdue follow-ups.
* **AI Sales Insights**: Generative strategies analyzing historical physician sentiments, competitor mentions, and product interests.

---

## 4. Tech Stack

### Frontend
* **React 19** & **TypeScript** — Core component tree and type safety
* **Redux Toolkit (RTK)** — Global state management and action routing
* **Tailwind CSS** — Modern, responsive layout styling
* **React Hook Form** — Form validation and dirty-state tracking
* **Axios** — API communication client

### Backend
* **FastAPI** — Python web framework
* **SQLAlchemy 2.0** — Modern Object-Relational Mapper (ORM)
* **Alembic** — Relational database schema migration runner
* **Psycopg 3** — Modern PostgreSQL database driver

### AI & Agents
* **LangGraph (0.2.62)** — Graph-based conversational state machine
* **LangChain (0.3.13)** — AI utilities and prompt-template abstractions
* **Groq API** — Ultra-fast model inference
* **gemma2-9b-it** — Primary LLM for extraction, parsing, and classification
* **llama-3.3-70b-versatile** — Fallback LLM for high reliability

---

## 5. Architecture

```
┌─────────────────────────────────  Browser  ─────────────────────────────────┐
│  React 19 + TypeScript (Vite)                                               │
│                                                                             │
│  ┌─────────────────────────┐          ┌──────────────────────────────────┐  │
│  │   Interaction Form      │◄────────►│         AI Chat Panel            │  │
│  │   (React Hook Form)     │  Redux   │      (Conversational Chat)       │  │
│  └────────────┬────────────┘  Store   └────────────────┬─────────────────┘  │
│               │                                        │                    │
└───────────────┼──────────────────── Axios ─────────────┼────────────────────┘
                │ /interaction /hcp /followups           │ /chat
┌───────────────▼────────────────────────────────────────▼────────────────────┐
│  FastAPI (app/api)          Pydantic v2 validation · CORS · Route Handlers  │
│       │                                                                     │
│       │ REST handlers                            POST /chat ──► StateGraph  │
│       ▼                                                              (Agent)│
│  CRUD Layer (app/crud) ◄────────────── 5 Tools ◄───────────────────┤        │
│       │                                                              │      │
│       ▼                                                       Groq Client   │
│  SQLAlchemy 2.0 ORM (app/models)                             (LLM Inferences)
└───────┬─────────────────────────────────────────────────────────────────────┘
        ▼
   PostgreSQL (hcps · interactions · followups · audit_logs · chat_messages)
```

---

## 6. LangGraph Workflow

Every conversational message submitted to the `/chat` endpoint is processed through a structured StateGraph workflow defined in `backend/app/langgraph/graph.py`:

```
START ──► intent_detection ──► tool_selection ──► tool_execution
                                                       │
END ◄── response_generator ◄── database ◄── llm_validation
```

* **Intent Detection**: The primary LLM analyzes the user input to classify it into one of 6 intents (`log_interaction`, `edit_interaction`, `lookup_history`, `schedule_followup`, `generate_insights`, or `general_chat`).
* **Tool Selection**: Directs the flow to the mapped tool. If an edit is requested but no active interaction is in draft, it routes to `LogInteraction` to seed a new session.
* **Tool Execution**: Runs the selected backend tool using a database transaction session.
* **LLM Validation**: Sanity checks the extracted fields (verifies dates are reasonable, duration is plausible, and coordinates are within bounds).
* **Database Commit**: Commits changes to PostgreSQL and registers field-level differences to the `audit_logs` table (if editing).
* **Response Generator**: Composes a natural, conversational response summarizing what was completed.

---

## 7. The Five LangGraph Tools

The agent leverages five custom tools defined in `backend/app/langgraph/tools.py`:

1. **LogInteraction**: Extracts form fields into strict JSON (leaving missing details as `null` to avoid hallucinations), matches or creates the HCP, saves the interaction, and returns a `form_patch` payload with an AI confidence score.
2. **EditInteraction**: Compares conversational updates to the current draft and outputs a minimal patch. It logs all changes to `audit_logs` under `changed_by='ai_agent'`.
3. **LookupHCPHistory**: Matches HCP name, aggregates past meeting notes, product coverage statistics, sentiment trends, and average days between visits.
4. **ScheduleFollowUp**: Parses natural language dates (e.g. *"next Friday"*) to concrete ISO formats, auto-suggests sentiment-based targets (7 days for positive meetings, 14 days for neutral/negative), and syncs `followup_date`.
5. **GenerateSalesInsights**: Feeds HCP history to the LLM to output next-best-action recommendations, product positioning tips, and objections to prepare for.

---

## 8. Folder Structure

```
hcp-crm/
├── backend/
│   ├── app/
│   │   ├── api/            # API endpoints (chat, interactions, hcps, followups)
│   │   ├── crud/           # Database CRUD (with audit logs & auto get-or-create)
│   │   ├── database/       # SQLAlchemy engine & session configurations
│   │   ├── langgraph/      # LangGraph state, tools, router graph, & agents
│   │   ├── models/         # SQLAlchemy models (HCP, Interaction, AuditLog, etc.)
│   │   ├── schemas/        # Pydantic v2 schemas for request/response serialization
│   │   ├── services/       # Groq API client with fallback retry orchestration
│   │   ├── config.py       # Pydantic Settings management (sources from environment)
│   │   ├── main.py         # FastAPI application entry, CORS, and startup hooks
│   │   └── seed.py         # DB seeding script (HCPs, interactions, follow-ups)
│   ├── alembic/            # DB migrations folder
│   │   ├── versions/       # DDL migration scripts
│   │   └── env.py          # Alembic environment hook
│   ├── scripts/            # Helper scripts (verify_groq.py tool suite test)
│   ├── requirements.txt    # Backend python package dependencies
│   └── alembic.ini         # Database migration runner configuration
└── frontend/
    ├── src/
    │   ├── components/     # UI components (forms, layouts, panels)
    │   ├── hooks/          # React hooks (Redux selectors, custom event hooks)
    │   ├── layouts/        # Application layout structures (Sidebar, main panel)
    │   ├── pages/          # Root page views (Log, Directory, History, Follow-ups)
    │   ├── redux/          # Redux toolkit store and slices
    │   ├── services/       # Axios API clients for backend routes
    │   └── types/          # TypeScript domain type interfaces matching backend
    ├── package.json        # Frontend node packages
    ├── tailwind.config.js  # Styling variables config
    └── vite.config.ts      # Vite compilation configurations
```

---

## 9. Database Schema

All database models use UUID primary keys and enforce foreign key cascades.

```
hcps                          interactions                     followups
─────                         ────────────                     ─────────
id            UUID PK         id               UUID PK         id             UUID PK
name          text UQ idx     hcp_id           FK→hcps ⤵ CASC  interaction_id FK→interactions ⤵ CASC
specialty     text            interaction_type ENUM            date           date idx
hospital      text            meeting_date     date idx        status         ENUM(pending|completed|cancelled)
city          text            duration_minutes int             notes          text
created_at    timestamptz     products         text[]          created_at     timestamptz
updated_at    timestamptz     samples_shared   text[]          updated_at     timestamptz
                              brochures_shared text[]
                              competitor_mentioned text
audit_logs                    sentiment        ENUM            chat_messages
──────────                    summary/notes    text            ─────────────
id            UUID PK         followup_date    date            id          UUID PK
interaction_id FK ⤵ CASC idx  ai_confidence    float           session_id  text idx
field_name    text            source           text            role        text
old_value     text            created_at       timestamptz     content     text
new_value     text            updated_at       timestamptz     tool_name   text
changed_by    user|ai_agent                                    extra_data  jsonb
change_reason text                                             created_at  timestamptz
created_at    timestamptz
```

---

## 10. Installation & Run Guide

### Prerequisites
* **Python 3.12** or higher
* **Node.js 20** or higher
* **PostgreSQL 15** or higher

### 1. Database Setup
Ensure PostgreSQL is running on port `5432` and create a database named `hcp_crm`:
```sql
CREATE DATABASE hcp_crm;
```

### 2. Backend Setup
```bash
# Navigate to the backend folder
cd backend

# Create a virtual environment
python -m venv .venv

# Activate the virtual environment
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create your configuration environment file
cp .env.example .env
# Open .env and add your GROQ_API_KEY and modify DATABASE_URL if necessary.

# Apply database migrations
alembic upgrade head

# Seed initial database records
python -m app.seed

# Run the FastAPI server
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
# Navigate to the frontend folder
cd ../frontend

# Install node dependencies
npm install

# Create environment configuration file
cp .env.example .env

# Start the Vite development server
npm run dev
```
Open **http://localhost:5173** to view the application.

---

## 11. Environment Variables

### Backend (`backend/.env`)

| Variable | Default Value | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/hcp_crm` | Connection URL for the database (using `psycopg` v3 driver) |
| `GROQ_API_KEY` | *(empty)* | **Required**. Your personal Groq console API key |
| `GROQ_PRIMARY_MODEL` | `gemma2-9b-it` | Primary LLM model for intent and extraction |
| `GROQ_FALLBACK_MODEL` | `llama-3.3-70b-versatile` | Backup model in case of high network congestion |
| `CORS_ORIGINS` | `["http://localhost:5173","http://localhost:3000"]` | JSON formatted array list of allowed CORS requests |
| `ENVIRONMENT` | `development` | Setting to display debug options and logger verbose profiles |

### Frontend (`frontend/.env`)

| Variable | Default Value | Purpose |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | Target URL prefix of the FastAPI REST endpoints |

---

## 12. API Documentation

Once the backend is running, the interactive Swagger documentation is available at **http://localhost:8000/docs**.

| Method | Path | Description |
| --- | --- | --- |
| **POST** | `/api/v1/chat` | AI conversation route. Parses message and fires LangGraph agents. |
| **POST** | `/api/v1/interaction` | Creates a new meeting record. Supports inline HCP registration. |
| **PUT** | `/api/v1/interaction/{id}` | Patches an existing meeting record and triggers audit logs. |
| **GET** | `/api/v1/interaction` | Returns interaction log feed. Supports filters (HCP, sentiment, dates). |
| **GET** | `/api/v1/interaction/{id}` | Fetches a single interaction with matched HCP data. |
| **GET** | `/api/v1/interaction/{id}/audit-log` | Returns field modification log history. |
| **DELETE** | `/api/v1/interaction/{id}` | Deletes the interaction (Cascades follow-ups & audit logs). |
| **GET** | `/api/v1/hcp` | Lists physician directory with search filters and summaries. |
| **GET** | `/api/v1/hcp/{id}` | Returns profile of a single physician with engagement stats. |
| **POST** | `/api/v1/hcp` | Registers a new healthcare professional profile. |
| **PUT** | `/api/v1/hcp/{id}` | Edits a healthcare professional profile. |
| **GET** | `/api/v1/followups` | Lists active schedules and follow-up flags. |
| **PUT** | `/api/v1/followups/{id}` | Modifies status (pending/completed/cancelled) of a follow-up. |
| **GET** | `/health` | Server liveness check endpoint. |

---

## 13. Screenshots

The application user interface consists of the following view dashboards:

*   **Home Dashboard (Log Interaction)**: Includes the interactive split-pane panel: the manual schema form on the left, and the chat panel on the right.
    *   *Screenshot Placeholder: `docs/screenshots/log_interaction.png`*
*   **AI Chat Assistant**: Real-time logging panel displaying structured LLM tool outputs and intent feedback.
    *   *Screenshot Placeholder: `docs/screenshots/chat_panel.png`*
*   **HCP Directory**: Summary of registered physicians, contact settings, and calculated interaction statistics.
    *   *Screenshot Placeholder: `docs/screenshots/hcp_directory.png`*
*   **Interactions Feed**: Full historical logs of past meetings, featuring quick filters, audit logs, and detail panels.
    *   *Screenshot Placeholder: `docs/screenshots/interactions_list.png`*
*   **Follow-Ups**: Pending sales representative tasks, flagging overdue deadlines and completed visits.
    *   *Screenshot Placeholder: `docs/screenshots/follow_ups.png`*

---

## 14. Walking Through a Live Demo

To test the application's AI extraction and validation features, open http://localhost:5173/ and try typing the following steps into the AI assistant:

1. **Extraction**:
   > *"I had a great 30-minute meeting with Dr. Anjali Sharma today at City General. We discussed Cardiozen XR, and I left 5 samples. She was extremely positive but mentioned Vascunorm. Follow up in two weeks."*
   * *Result: Notice the HCP fields are identified, and the products, samples, competitor, sentiment, and follow-up date fields fill in automatically on the left.*
2. **Interactive Edit**:
   > *"Actually, the meeting was 45 minutes long, not 30."*
   * *Result: The duration field updates immediately without wiping other fields.*
3. **Lookup History**:
   > *"What did we talk about with Dr. Sharma last time?"*
   * *Result: The assistant fetches previous visits and displays key highlights in the chat window.*
4. **Insights Generation**:
   > *"Give me sales insights for Dr. Anjali Sharma."*
   * *Result: The assistant analyzes the full profile and returns custom recommendations.*
5. **Commit**:
   * Click **Save Interaction** at the bottom to finalize.

---

## 15. Future Improvements

* **Voice Dictation Input**: Incorporate speech-to-text directly in the chat panel to let representatives dictate notes on-the-go.
* **OCR Document Parsing**: Allow reps to upload images of hand-written physician requests, automatically parsing lists into samples.
* **Calendar Sync Integrations**: Sync scheduled follow-ups with Google Calendar or Outlook.
* **Aggregated Insights Analytics**: Implement analytics tracking physician sentiment trends across region populations.
* **Mobile Companion Application**: Native iOS/Android app optimizing mobile layouts for field travel.
