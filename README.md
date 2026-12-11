---
title: Mainak Sen — AI & Systems Storefront
emoji: 🚀
colorFrom: yellow
colorTo: blue
sdk: gradio
app_file: app.py
pinned: false
---

# Mainak Sen — AI & Systems Portfolio Storefront

**B.Tech CSE (AI & ML) student at SRM Institute of Science and Technology (`2027`, CGPA `9.42/10`)**, focused on Retrieval-Augmented Generation (RAG), Agentic AI guardrails, applied NLP/ML, and backend/data systems.

[GitHub](https://github.com/Mainak156) · [LinkedIn](https://www.linkedin.com/in/techmainak001/) · [Instagram](https://www.instagram.com/mainak_builds/) · [Email](mailto:ms3844@srmist.edu.in)

---

## Explore My Engineering Life

This portfolio is designed as a technical storefront rather than a conventional resume page. The experience follows a familiar e-commerce flow: browse a prioritized catalog, inspect evidence, collect relevant work, and export a focused result.

### Storefront Concept

- **Domain-Prioritized Catalog:** Core AI/ML, RAG, Agentic AI safety, legal/document NLP, and industrial IoT work appears first. Certifications, workshops, conferences, volunteering, school tests, extracurriculars, and interests remain accessible in a structured archive rather than competing with the primary engineering narrative.
- **Interactive AI Concierge & Grounded RAG:** Visitors can ask technical questions about my projects and experience. Responses are grounded in indexed portfolio knowledge and include source provenance, so claims stay tied to the underlying project or archive entry.
- **Shortlist Bag & Tailored Resume/Brief Export:** Visitors collect relevant catalog items into a shortlist and generate a focused summary or PDF tailored to a role, domain, or hiring context.

The interaction model is intentionally simple:

```text
Explore catalog → Filter by domain → Inspect evidence
       ↓                   ↓
Ask the concierge    Add to shortlist
       ↓                   ↓
Grounded answer      Tailored brief / resume PDF
```

---

## Core Domain Highlights

| Build / Internship | What it demonstrates |
|---|---|
| **ProofRAG** — Evidence-verified RAG framework | PDF, Markdown, and TXT ingestion; ChromaDB + Hugging Face embeddings; OKF source/page provenance; 2-layer citation verification; safe refusal; Python API + REST API + CLI; 8 `pytest` modules. |
| **Agentic AI Guardrails (Samsung PRISM)** | Modular guardrail framework benchmarking 6+ LLMs across 500+ agent runs to study unsafe outputs, alignment, failure modes, and controlled decision-making. |
| **Judicial Workflow & Legal NLP System (High Court at Calcutta)** | RBAC judicial workflow for 1,000+ records with real-time tracking and SMS alerts (~70% manual effort reduction); legal PDF classification across 1,200+ PDFs at ~92% accuracy, processing 500 files in under 20 minutes. |
| **AI Exam Prep & Auto-Evaluation System (SRMIST)** | RAG-based assessment across 6+ question types using Chroma + LangChain with Llama-3.3-70B; ~85–90% answer relevance accuracy and 60%+ reduction in manual evaluation effort. |
| **Industrial IoT Telemetry & Dashboarding (TANSAM & Siemens CoE)** | Hands-on industrial IoT telemetry visualization and dashboarding internship focused on practical Industry 4.0 data workflows. |

---

## Repository Layout

The project currently provides the structured foundation for the storefront:

```text
D:\Portfolio\
├── app\
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   └── data_loader.py
├── data\
│   ├── __init__.py
│   └── portfolio_data.py
├── exports\
├── requirements.txt
├── .env.example
├── .env
└── msportfolioenv\
```

Upcoming modules will plug into this structure:

- `app/rag_engine.py` — ChromaDB indexing, NVIDIA-compatible embeddings, retrieval, and grounded answer generation.
- `app/pdf_export.py` — Tailored brief and resume/PDF generation.
- `app/main.py` — FastAPI application, routes, and storefront API.
- `templates\` — Server-rendered editorial storefront interface.

The existing `msportfolioenv` and `.env` are local project assets and should not be committed.

---

## Setup

Run these commands from `D:\Portfolio` in PowerShell.

### 1. Activate the virtual environment

```powershell
Set-Location "D:\Portfolio"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\msportfolioenv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure NVIDIA Build

Copy `.env.example` to `.env`, then set your API key and the NVIDIA Build model IDs:

```dotenv
NVIDIA_API_KEY=nvapi-your-key-here
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_CHAT_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
NVIDIA_EMBED_MODEL=nvidia/nemotron-3.5-embed-1b
```

Create a free NVIDIA Build account and API key at:

<https://build.nvidia.com/>

The application uses the OpenAI-compatible NVIDIA Build endpoint, so the chat and embedding integrations can remain on the free NVIDIA Build tier without introducing paid API dependencies.

### 4. Configure Supabase and Email

Copy `.env.example` to `.env` and set:

```dotenv
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-secret-key
RESEND_API_KEY=re_xxxxxxxxxxxx
MAIL_FROM=Mainak Sen <onboarding@resend.dev>
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=mainak1331sen@gmail.com
SMTP_PASS=your16charapppassword
OWNER_NOTIFY_EMAIL=mainak1331sen@gmail.com
ADMIN_KEY=change-me-secret
LINKEDIN_URL=https://www.linkedin.com/in/techmainak001/
PORTFOLIO_URL=https://ms-portfolio-ht7p.onrender.com/
```

The `SUPABASE_SERVICE_ROLE_KEY` is server-only and must never be exposed to the
browser. If Supabase variables are absent in local development, the app uses
process-local in-memory visitor storage so it can still start.

Gmail SMTP is used whenever `SMTP_HOST`, `SMTP_USER`, and `SMTP_PASS` are
configured. Use a Gmail app password for `SMTP_PASS`; the app connects with
`smtplib.SMTP_SSL` on port 465. `RESEND_API_KEY` remains an optional fallback
when Gmail SMTP is not configured. Every visitor check-in sends an owner alert
to `OWNER_NOTIFY_EMAIL` (default `mainak1331sen@gmail.com`) and, for valid
email contacts, a visitor welcome email.

Run the following schema in the Supabase SQL editor before enabling production
visitor analytics:

```sql
create extension if not exists pgcrypto;

create table if not exists public.visitors (
  id uuid primary key default gen_random_uuid(),
  session_token text not null unique,
  name text not null,
  contact text not null,
  organization text not null,
  visitor_role text not null,
  visit_count integer not null default 1,
  welcome_email_sent boolean not null default false,
  first_seen_at timestamptz not null default now(),
  last_seen_at timestamptz not null default now()
);

create unique index if not exists visitors_contact_idx
  on public.visitors (contact);

create table if not exists public.visitor_events (
  id uuid primary key default gen_random_uuid(),
  visitor_id uuid not null references public.visitors(id) on delete cascade,
  session_token text not null,
  event_type text not null,
  event_detail jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists visitor_events_visitor_created_idx
  on public.visitor_events (visitor_id, created_at desc);
create index if not exists visitor_events_type_idx
  on public.visitor_events (event_type, created_at desc);
```

The FastAPI app uses the service role key for server-side table access. Enable
RLS only if you also add explicit service-role policies; the server-side client
uses the service role key and is not exposed to browsers.

### 5. Run the FastAPI server

Once `app/main.py` is added, start the application with:

```powershell
uvicorn app.main:app --reload
```

The server will then be available at `http://127.0.0.1:8000`; interactive API documentation will be available at `http://127.0.0.1:8000/docs`.

---

## Deploy Live on Hugging Face Spaces (Free Forever)

1. Open the existing [Mainak Sen portfolio Space](https://huggingface.co/spaces/MainakSen/mainak-portfolio), or create it with the **Gradio** SDK and `app.py` as the app file.
2. Select **CPU Basic** free hardware for the Space.
3. In the Space, open **Settings → Variables and secrets** and add `NVIDIA_API_KEY` and `ADMIN_KEY` as secrets. Use a strong, unique value for `ADMIN_KEY`.
4. Push this repository to the Space's Git remote and wait for the build to finish. The app runs on port `7860`, mounts the status view at `/gradio`, and keeps the storefront at `/`.

The Space's CPU Basic hardware is free; NVIDIA Build remains on its free tier when the configured API key has free-tier access.

---

## Design & Engineering Standards

- **Dark editorial-engineering aesthetic:** Deep slate/charcoal surfaces, warm champagne or crisp cyan accents, clean typography, generous spacing, and no visual clutter.
- **Typed Pydantic v2 schemas:** Catalog items, archive entries, and profile data are validated as structured Python objects.
- **Citation-ready document chunking:** Projects, skills, and archive entries are converted into rich ChromaDB-ready documents with stable IDs and metadata.
- **Grounded AI behavior:** Answers are intended to use indexed portfolio evidence and source provenance instead of unsupported claims.
- **NVIDIA Build integration:** Free-tier chat and embedding models are configured through the OpenAI-compatible NVIDIA endpoint with zero paid API dependencies.
