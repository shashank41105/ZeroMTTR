# ZeroMTTR

**AI-Powered Multi-Agent SRE Incident Commander and Event-Driven Slack Gateway**

ZeroMTTR is an advanced multi-agent system designed to act as an automated Site Reliability Engineering (SRE) Incident Commander. By utilizing an event-driven Slack gateway and integrating with vector databases and Large Language Models (LLMs), ZeroMTTR drastically reduces Mean Time To Resolution (MTTR) by autonomously triaging alerts, proposing resolutions, and generating post-mortem reports.

![ZeroMTTR Architecture](assets/architecture.png)

## Architecture Overview

The ZeroMTTR system is built on a robust architecture that facilitates seamless communication between incident reporters, automated agents, and infrastructure components:

### 1. Web Gateway
- **Slack Gateway (FastAPI):** Serves as the entry point for incident alerts via Slack Slash Commands (`/incident-alert`). It handles URL verification, interactive component actions (approvals/denials), and queues background tasks.

### 2. Core AI Engine & Orchestration
- **Incident Commander:** Orchestrates the entire incident lifecycle by coordinating specialized agents.
- **Triage-Investigator (Agent 1):** Extracts entities from alerts, queries logs, searches runbooks, and scopes the blast radius.
- **Runbook-Resolver (Agent 2):** Formulates step-by-step resolution proposals and applies root cause analysis based on similar past incidents.
- **Comms-Advisor (Agent 3):** Generates non-technical summaries and updates for stakeholders.
- **Historian (Agent 4):** Automatically compiles comprehensive Markdown post-mortem reports and commits them directly to a GitHub repository.
- **LLM Handler:** Provides resilient routing and fallbacks across different LLM providers (Groq, Gemini, OpenAI) to ensure high availability of the AI models.

### 3. Infrastructure & State Management
- **Incident State Manager:** A process-local in-memory store tracking incidents through various stages (Triage -> Resolution -> Post-Mortem). Note that this state is lost on restart and is not shared across workers or replicas.
- **Knowledge Base (Supabase & pgvector):** Stores embeddings of runbooks, logs, and historical post-mortems using `sentence-transformers` to provide context-aware insights.

## Features

- **Triage:** Instant alert parsing, log aggregation, and context gathering.
- **Resolution:** Intelligent runbook extraction and automated resolution proposals sent to a Slack thread with interactive `Approve Fix ✔️` / `Deny Fix ❌` buttons.
- **Post-Mortem:** Automated drafting of post-incident review (PIR) reports and uploading to GitHub for historical tracking and future agent training.
- **Multi-LLM Fallback:** Graceful degradation across Groq, Gemini, and OpenAI APIs to ensure uninterrupted service.

## Tech Stack

- **Framework:** FastAPI, Uvicorn
- **Integration:** Slack SDK, PyGithub
- **Database/Vector Store:** Supabase, pgvector
- **AI/ML:** sentence-transformers, Google Generative AI (Gemini), OpenAI, Groq
- **Environment Management:** python-dotenv, python-multipart

## Setup and Installation

### Prerequisites
- Python 3.8+
- Supabase account with `pgvector` enabled
- Slack App with slash command and interactivity enabled
- API Keys for GitHub, Supabase, and at least one LLM provider (Groq, Gemini, or OpenAI)

### Installation Steps

1. **Clone the repository:**
   ```bash
   git clone https://github.com/shashank41105/ZeroMTTR.git
   cd ZeroMTTR
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Create a `.env` file in the root directory and populate it with the required credentials:
   ```env
   # Slack Configuration
   SLACK_BOT_TOKEN=xoxb-...
   SLACK_SIGNING_SECRET=...

   # Supabase Configuration
   SUPABASE_URL=...
   SUPABASE_KEY=...

   # LLM API Keys (At least one required)
   GROQ_API_KEY=...
   GEMINI_API_KEY=...
   OPENAI_API_KEY=...

   # GitHub Configuration (For Post-Mortem Storage)
   # If missing or invalid, post-mortems will fall back to local storage.
   GITHUB_TOKEN=...
   GITHUB_REPO=owner/repository
   ```

4. **Database Setup & Data Ingestion (Supabase):**
   Before running the app, you need to set up the vector database schema in Supabase.
   In your Supabase SQL Editor, run the following to create the `runbooks` table and `match_runbooks` RPC function for similarity search:

   ```sql
   create extension if not exists vector;

   create table if not exists runbooks (
     id bigint primary key generated always as identity,
     content text,
     metadata jsonb,
     embedding vector(384)
   );

   create or replace function match_runbooks (
     query_embedding vector(384),
     match_threshold float,
     match_count int
   )
   returns table (
     id bigint,
     content text,
     metadata jsonb,
     similarity float
   )
   language sql stable
   as $$
     select
       runbooks.id,
       runbooks.content,
       runbooks.metadata,
       1 - (runbooks.embedding <=> query_embedding) as similarity
     from runbooks
     where 1 - (runbooks.embedding <=> query_embedding) > match_threshold
     order by similarity desc
     limit match_count;
   $$;
   ```

   After the DB is ready, ingest your runbooks using the ingestion script (ensure you have `.md` files in a `knowledge_base/` folder):
   ```bash
   python ingest.py
   ```

5. **Run the Application:**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```
   *Note: For local development, you may need to use [ngrok](https://ngrok.com/) to expose your local server to the Slack API.*

## Usage

1. **Trigger an Incident Alert:**
   In your Slack workspace, use the configured slash command:
   ```text
   /incident-alert Database connection timeout in production cluster us-east-1
   ```
2. **Review the Proposal:**
   The Incident Commander will process the alert, retrieve logs, and post a resolution proposal in a new Slack thread.
3. **Approve or Deny:**
   Click the **Approve Fix ✔️** button to proceed with the resolution.
4. **Finalization:**
   Upon approval, the Comms-Advisor will post a final stakeholder update, and the Historian will generate and commit a post-mortem to GitHub.

## Contributing

Contributions, issues, and feature requests are welcome!

## License

MIT License
