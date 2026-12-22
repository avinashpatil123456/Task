# AI-Based Support Ticket Summarization API

A small FastAPI service that turns a customer support ticket into a summary,
category, priority and suggested action.

> **Important:** this project ships with a **mock LLM** (`MockLLMClient`) that
> uses keyword rules. It is **not** a real AI model. It exists so the project
> runs locally without a paid API key.

## Features

- `POST /summarize-ticket` endpoint
- Input validation with Pydantic
- Structured prompt that requests JSON output
- Validation of the LLM reply, with a safe fallback
- Timeout and error handling that hides internal details
- Replaceable LLM client
- Swagger UI documentation and pytest tests

## Technologies

Python 3.10+, FastAPI, Uvicorn, Pydantic v2, pytest, HTTPX

## Project Structure

```text
ticket-summarization-api/
├── app/
│   ├── __init__.py
│   ├── main.py       # Routes
│   ├── schemas.py    # Pydantic models
│   ├── services.py   # LLM clients and business logic
│   └── prompts.py    # Prompt templates
├── tests/
│   ├── __init__.py
│   └── test_api.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation

Open a terminal in the project folder.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and try again.

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run the Project

```bash
python -m uvicorn app.main:app --reload
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>

Press `Ctrl+C` to stop the server.

## API Endpoint

### `POST /summarize-ticket`

| Field       | Type    | Rules                                        |
|-------------|---------|----------------------------------------------|
| `ticket_id` | integer | Greater than 0                               |
| `text`      | string  | 10 to 5000 characters, after trimming spaces |

**Sample request**

```json
{
  "ticket_id": 101,
  "text": "I was charged twice for my subscription. Please refund me."
}
```

**Sample response (200)**

```json
{
  "ticket_id": 101,
  "status": "success",
  "data": {
    "summary": "[MOCK] Customer wrote: I was charged twice for my subscription. Please refund me.",
    "category": "billing",
    "priority": "high",
    "suggested_action": "Check the payment records and contact the customer."
  }
}
```

**Fallback response (200)**, returned when the LLM errors, times out or sends
an invalid reply:

```json
{
  "ticket_id": 101,
  "status": "fallback",
  "data": {
    "summary": "Automatic summary is unavailable for this ticket.",
    "category": "general",
    "priority": "medium",
    "suggested_action": "Review the ticket manually."
  }
}
```

Invalid input returns **422** with a description of the invalid field.

Allowed categories: `billing`, `technical`, `account`, `general`.
Allowed priorities: `low`, `medium`, `high` (the mock only uses the last two).

## Test with Postman

1. Create a new request and select **POST**.
2. Enter `http://127.0.0.1:8000/summarize-ticket`.
3. Open **Body**, choose **raw**, then **JSON**.
4. Paste the sample request and click **Send**.

## Run the Tests

```bash
python -m pytest -v
```

The server does not need to be running.

## Connect a Real LLM

1. In `app/services.py`, create a class that inherits from `LLMClient`.
2. Implement `async def generate(self, system_prompt, user_prompt) -> str`
   using your provider's **async** SDK or `httpx.AsyncClient`. A blocking call
   would freeze the server and prevent the timeout from working.
3. Read the API key from an environment variable. Never commit it.
4. Return your new class from `get_llm_client()`.

Validation, timeout and fallback handling keep working without changes.

## Limitations

- The mock does not understand meaning or negation.
- There is no authentication or rate limiting; add both before public use.

## GitHub Setup

1. Create an **empty** repository on GitHub named `ticket-summarization-api`
   (do not add a README or `.gitignore` there).
2. In the project folder, run:

```bash
git init
git add .
git commit -m "Initial commit: ticket summarization API"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ticket-summarization-api.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. GitHub may ask you to sign
in through the browser. Account passwords are not accepted for Git pushes.
