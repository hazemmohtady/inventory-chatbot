# Inventory Chatbot Assignment

Minimal Python AI chat service without Flask/FastAPI.

## Tech Constraints

- Standard library HTTP server (`http.server`)
- `pydantic` for validation
- Official provider APIs via HTTP (`urllib`)

## Project Structure

- `app.py`: HTTP server and routes (`/api/chat`, UI)
- `llm.py`: OpenAI/Azure request wrapper
- `intents.py`: intent detection and SQL hints
- `sessions.py`: in-memory conversation state
- `models.py`: request/response schemas
- `config.py`: `.env` loading and settings
- `ui/index.html`: minimal web chat

## Setup

1. Install Python 3.10+ and `pydantic`.
2. Copy `.env.example` to `.env`.
3. Fill API credentials.

Example:

```powershell
Copy-Item .env.example .env
```

`.env` example (do not commit real keys):

```env
LLM_PROVIDER=openai
MODEL_NAME=gpt-5-mini
HOST=127.0.0.1
PORT=8000
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_VERSION=2024-10-21
AZURE_OPENAI_DEPLOYMENT=
TEMPERATURE=0
MAX_TOKENS=600
```

## Run

```powershell
py app.py
```

Server starts at:

- `http://127.0.0.1:8000/` (UI)
- `POST http://127.0.0.1:8000/api/chat`

Windows note:

- If `python app.py` does not run because of PATH/shim issues, use `py app.py`.

## Open The App

1. Start the server:
```powershell
py app.py
```
2. Open browser:
- `http://127.0.0.1:8000/`
3. In the UI:
- Enter a `session id` (for example `demo-1`)
- Ask a question (for example `How many assets by site?`)
- Press `Send`

## API

Request:

```json
{
  "session_id": "demo-1",
  "message": "How many assets are there per site?"
}
```

Response:

```json
{
  "natural_language_answer": "...",
  "sql_query": "SELECT ...",
  "token_usage": {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_tokens": 0
  },
  "latency_ms": 1234,
  "model": "gpt-5-mini"
}
```

## Provider Switch

Set in `.env`:

- `LLM_PROVIDER=openai`
or
- `LLM_PROVIDER=azure`

Azure requires:

- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_DEPLOYMENT`
- `AZURE_OPENAI_API_VERSION`
