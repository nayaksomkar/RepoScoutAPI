# RepoScoutAPI

Analyze any GitHub profile using AI. Fetch repos, read their READMEs, summarize them, and ask questions — all from your terminal.

AI runs through [LLMPing](https://github.com/nayaksomkar/LLMPing), a Docker container that connects to Mistral, Groq, Gemini, or Cerebras.

---

## Quick Start (5 steps)

### Step 1 — Install Python dependencies

```bash
uv venv && source .venv/bin/activate
uv pip install -r pyproject.toml
```

### Step 2 — Add your API keys

```bash
cp .env.example .env
```

Open `.env` and fill in at least one key:
- `MISTRAL_API_KEY=...`
- `GROQ_API_KEY=...`
- `GEMINI_API_KEY=...`
- `CEREBRAS_API_KEY=...`

### Step 3 — Build the AI engine (Docker)

```bash
git clone https://github.com/nayaksomkar/LLMPing.git
cd LLMPing
docker build -t llmping .
cd ..
```

### Step 4 — Start the AI engine

```bash
docker run --rm -d -p 8000:8000 \
  -v $(pwd)/config.json:/app/config.json \
  -v $(pwd)/.env:/app/.env \
  --name llmping-server llmping
```

> Without this container running, AI features (summarize, query) will return empty responses.
> Fetching repos and READMEs still works without it.

### Step 5 — Run your first command

```bash
python server.py fetch nayaksomkar --numofrepo 2 --summarize
```

You should see:
```
Total repos: 44
  [1/2] mailFetcher [ok, summarized]
  [2/2] mailGraph [ok, summarized]
Saved 2 repos to nayaksomkar_readmes.json
```

Now ask a question about what you fetched:

```bash
python server.py query nayaksomkar_readmes.json -q "What tech stacks do these projects use?"
```

---

## What Just Happened

```
You typed a GitHub username
        ↓
RepoScoutAPI fetched their public repos + READMEs
        ↓
AI summarized each README
        ↓
You asked a question and AI answered it
```

---

## All Commands

### Fetch repos and READMEs from GitHub

| Command | What it does |
|---------|-------------|
| `python server.py fetch <username>` | Fetch all repos |
| `python server.py fetch <username> --numofrepo 5` | Fetch first 5 repos only |
| `python server.py fetch <username> --projects marble mailFetcher` | Fetch specific repos by name |
| `python server.py fetch <username> --summarize` | Fetch + AI-summarize each README |
| `python server.py fetch <username> --summarize --output myfile.json` | Fetch + summarize, save to custom file |

### Summarize READMEs (without re-fetching)

| Command | What it does |
|---------|-------------|
| `python server.py summarize nayaksomkar_readmes.json` | Summarize all READMEs in the file |
| `python server.py summarize nayaksomkar_readmes.json --output out.json` | Save to a new file instead of overwriting |

### Ask questions about the data

| Command | What it does |
|---------|-------------|
| `python server.py query nayaksomkar_readmes.json -q "your question"` | Ask a single question |
| `python server.py query-interactive nayaksomkar_readmes.json` | Keep asking questions in a loop |

### Start the API server

| Command | What it does |
|---------|-------------|
| `python server.py serve` | Start FastAPI server on port 8000 |
| `python server.py serve --port 9000 --reload` | Start on a different port with auto-reload |
| `uvicorn main:app --reload` | Alternative way to start |

---

## The JSON File

When you run `fetch`, a file named `<username>_readmes.json` is created:

```json
{
  "logs": [],
  "repos": [
    {
      "index": 1,
      "name": "mailFetcher",
      "readme": "# Gmail Fetcher\n\nAuthenticate with Google OAuth...",
      "readme_found": true,
      "summary": "mailFetcher is a web app...",
      "isSummarised": true
    }
  ]
}
```

This file is used by `summarize` (to add AI summaries) and `query` (to answer questions).

---

## API Endpoints

Start the server first:

```bash
python server.py serve
```

Then call these endpoints:

| Method | Endpoint | What it does | Example |
|--------|----------|-------------|---------|
| `GET` | `/` | Health check | `curl http://localhost:8000/` |
| `GET` | `/health` | Active LLM config | `curl http://localhost:8000/health` |
| `POST` | `/analyze` | Full AI analysis of a user | `curl -X POST http://localhost:8000/analyze -H "Content-Type: application/json" -d '{"username":"torvalds"}'` |
| `POST` | `/summarize-repo` | Summarize a single repo | `curl -X POST http://localhost:8000/summarize-repo -H "Content-Type: application/json" -d '{"repo_name":"linux","description":"Linux kernel","language":"C","stars":200000,"readme":"# Linux..."}'` |

---

## Which File Should I Use?

| File | When to use it |
|------|---------------|
| `server.py` | **Main entry point.** Has all 5 modes: fetch, summarize, query, query-interactive, serve |
| `testrunner.py` | Same as server.py but without the `serve` mode |
| `main.py` | Only if you want the original FastAPI server + its basic CLI |
| `LLMfeed.py` | Only if you want to summarize a JSON file directly |
| `LLMQuery.py` | Only if you want to ask questions against a JSON file directly |

---

## Configuration

Edit `config.json` to change which AI model answers your queries:

```json
{
  "defaultProvider": "mistral",
  "defaultModel": "mistral-small-latest",
  "providerModels": [
    ["mistral", "mistral-small-latest"],
    ["groq", "llama-3.1-8b-instant"],
    ["google_genai", "gemini-2.5-flash"],
    ["cerebras", "gpt-oss-120b"]
  ]
}
```

- `defaultProvider` + `defaultModel` = which model is used
- `providerModels` = full list of available combos
- API keys go in `.env` (consumed by LLMPing, not this app)

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `summarize` or `query` returns empty | LLMPing container is not running. Run the `docker run` command from Step 4. |
| `fetch` finds 0 repos | Username doesn't exist or has no public repos. Double-check the spelling. |
| `query` says "No repository data" | You haven't run `fetch` yet. Run fetch first to create the JSON file. |
| `ModuleNotFoundError` | You forgot to install dependencies. Run `uv pip install -r pyproject.toml` inside your virtual env. |
| Port 8000 already in use | Either stop the other service, or use `python server.py serve --port 9000`. |

---

## Project Files

| File | Purpose |
|------|---------|
| `server.py` | CLI — fetch, summarize, query, query-interactive, serve |
| `testrunner.py` | CLI — same as server.py minus serve |
| `main.py` | FastAPI server + basic CLI |
| `LLMfeed.py` | Reads JSON, sends READMEs to LLM, writes summaries |
| `LLMQuery.py` | Reads JSON, answers questions using LLM |
| `github_fetcher.py` | Communicates with GitHub API |
| `summarizer.py` | Prompt templates sent to the LLM |
| `repo_analyzer.py` | LangGraph pipeline (used by /analyze endpoint) |
| `config.py` | Loads settings from config.json |
| `config.json` | Specifies which LLM provider and model to use |

---

## Tech Stack

- **FastAPI / Uvicorn** — web server
- **LangGraph** — multi-step AI workflows
- **httpx** — async HTTP client
- **LLMPing** — Docker container that proxies AI calls
- **python-dotenv** — loads `.env` variables
