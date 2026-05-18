# RecipeBot 🍳

A personalized recipe assistant with **persistent cross-session memory**, built with [Mem0](https://mem0.ai), Google Gemini, and FastAPI.

RecipeBot remembers your allergies, dietary preferences, and what you've liked or disliked — across every session, forever. You never have to repeat yourself.

---

## The Problem It Solves

Every recipe website treats you like a stranger on every visit. You filter for "no nuts", "vegetarian", "no mushrooms" every single time. RecipeBot solves this by maintaining a persistent memory layer per user — built on Mem0 — so the bot genuinely learns you over time.

**Session 1:**
> You: "I'm vegetarian and allergic to peanuts"
> Bot: *suggests options accordingly*

**Session 2, days later:**
> You: "What should I make for dinner?"
> Bot: *already knows you're vegetarian and allergic to peanuts — no re-asking*

---

## Features

- **Persistent cross-session memory** — powered by Mem0, memories survive restarts and new sessions
- **Per-user memory isolation** — each `user_id` has a completely separate memory space
- **6 memory categories** — allergies, dietary restrictions, cuisine preferences, ingredient dislikes, liked recipes, disliked recipes
- **LIFO memory cap** — each category stores at most 3 entries; oldest is evicted when the cap is reached, with a user notification
- **Allergy-safe** — allergies are treated as hard rules in the prompt, not soft preferences
- **Session history** — last 3 conversation turns are injected into each Gemini call for coherent follow-ups
- **Memory transparency** — inspect exactly what the bot knows about you via `!memories`
- **Forget-me support** — wipe all memories in one command via `!forget`
- **Three conversation modes** — open-ended ("what should I eat?"), ingredient-led ("I have eggs and spinach"), mood-led ("something spicy and Thai")

---

## Architecture

```
recipebot/
│
├── core/                        # Shared foundation
│   ├── config.py                # All env vars — single source of truth
│   └── constants.py             # MemoryCategory enum, cap message
│
├── mem0_client/                 # Dedicated Mem0 integration module
│   ├── client.py                # MemoryClient singleton
│   ├── operations.py            # add, search, get_all, delete, delete_all
│   └── lifo.py                  # Per-category cap enforcement
│
├── user_service/                # Owns everything about a user
│   ├── schemas.py               # UserSession, UserMemorySummary
│   └── service.py               # First-time detection, memory summary
│
├── recipe_service/              # Owns everything about recipes
│   ├── schemas.py               # RecipeContext (structured memories)
│   ├── prompts.py               # System prompt templates
│   └── service.py               # Gemini calls — generate() and extract_memories()
│
├── chat_service/                # Orchestration layer
│   ├── schemas.py               # ChatRequest, ChatResponse
│   └── service.py               # Ties user + memory + recipe together
│
├── api/                         # Thin HTTP layer — no business logic
│   ├── main.py                  # FastAPI app, middleware, router registration
│   └── routes/
│       ├── chat.py              # POST /chat/
│       ├── memory.py            # GET + DELETE /memories/{user_id}
│       └── health.py            # GET /health
│
└── cli/
    └── client.py                # Terminal chat interface
```

### How a single chat turn works

```
User message
      │
      ▼
[1] get_all(user_id)               ← fetch ALL memories from Mem0
      │                               (not search — allergies must always be included)
      ▼
[2] RecipeContext.from_mem0_results()  ← structure memories by category
      │
      ▼
[3] build_system_prompt(context)   ← inject memories into Gemini system instruction
      │
      ▼
[4] Gemini generate()              ← produce recipe response with session history
      │
      ▼
[5] extract_memories()             ← second Gemini call to extract categorized facts
      │
      ▼
[6] operations.add() per fact      ← store each fact with category metadata in Mem0
      │
      ▼
[7] enforce_cap() per category     ← LIFO eviction if any category exceeds 3 entries
      │
      ▼
Reply + notifications returned to user
```

---

## Setup

### Prerequisites

- Python 3.10+
- A [Mem0 API key](https://app.mem0.ai) (free tier available)
- A [Gemini API key](https://aistudio.google.com/apikey) (free tier available)

### Install

```bash
git clone https://github.com/your-username/recipebot.git
cd recipebot
python3.10 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### Configure

Create a `.env` file in the project root:

```
MEM0_API_KEY=your_mem0_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-pro
```

To find which Gemini models are available to your key:

```python
import google.generativeai as genai
genai.configure(api_key="your_key")
for m in genai.list_models():
    if "generateContent" in m.supported_generation_methods:
        print(m.name)
```

### Run

**Terminal 1 — start the API:**
```bash
uvicorn api.main:app --reload
```

**Terminal 2 — start the CLI:**
```bash
python -m cli.client
```

---

## Using the CLI

```
╔═══════════════════════════════════════╗
║        🍳  RecipeBot  🍳              ║
║  Your personal recipe assistant       ║
║  with memory that never forgets you   ║
╚═══════════════════════════════════════╝
```

On first launch you'll be asked for a `user_id`. This is how Mem0 isolates your memory space from other users. Use any string — your name, an email, anything consistent.

**New users** get a gentle onboarding prompt asking about allergies or preferences. You can skip it and the bot will learn as you go.

**Returning users** go straight into chat — no re-onboarding.

### Special commands

| Command | What it does |
|---|---|
| `!memories` | Shows everything RecipeBot currently knows about you, grouped by category |
| `!forget` | Wipes all your memories (asks for confirmation first) |
| `!quit` | Exits the CLI |

### Example conversations

**Open-ended:**
```
You: What should I make for dinner tonight?
Bot: How about a lentil dal? It's vegetarian, takes about 30 minutes...
```

**Ingredient-led:**
```
You: I have chicken, spinach and garlic — what can I make?
Bot: A garlic butter chicken with wilted spinach would work well here...
```

**Mood-led:**
```
You: I want something spicy and Thai
Bot: Tom Kha with extra chilli would be perfect. Here's the recipe...
```

**Follow-up within a session:**
```
You: Make it less spicy
Bot: Sure — here's a milder version of that Tom Kha...
```

---

## API Reference

The API runs at `http://localhost:8000`. Interactive docs available at `http://localhost:8000/docs`.

### `POST /chat/`

Send a message and receive a memory-aware recipe response.

```bash
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "alice",
    "message": "suggest something for dinner",
    "history": []
  }'
```

```json
{
  "reply": "How about a mushroom risotto? ...",
  "notifications": []
}
```

### `GET /memories/{user_id}`

Inspect everything RecipeBot knows about a user, grouped by category.

```bash
curl http://localhost:8000/memories/alice
```

```json
{
  "user_id": "alice",
  "total_memories": 3,
  "categories": {
    "allergies": ["allergic to peanuts"],
    "dietary_restrictions": ["vegetarian"],
    "cuisine_preferences": ["loves Italian food"]
  }
}
```

### `DELETE /memories/{user_id}`

Wipe all memories for a user.

```bash
curl -X DELETE http://localhost:8000/memories/alice
```

```json
{
  "message": "All memories for 'alice' have been deleted."
}
```

### `GET /health`

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "ok",
  "timestamp": "2025-05-15T10:00:00+00:00"
}
```

---

## Configuration Reference

All configuration is driven by environment variables via `.env`:

| Variable | Required | Default | Description |
|---|---|---|---|
| `MEM0_API_KEY` | ✅ | — | Mem0 platform API key |
| `GEMINI_API_KEY` | ✅ | — | Google Gemini API key |
| `GEMINI_MODEL` | ❌ | `gemini-1.5-flash` | Gemini model to use |
| `MEMORY_CAP` | ❌ | `3` | Max memories per category per user |
| `MEMORY_TOP_K` | ❌ | `10` | Max memories fetched per turn |
| `HISTORY_CAP` | ❌ | `3` | Max conversation turns in session history |

---

## Design Decisions

**Why `get_all` instead of `search` for memory recall?**
Semantic search might not return an allergy if the user's message doesn't mention the relevant ingredient. Since allergies are safety-critical, we always fetch all memories (bounded by the cap at max 18 entries) and let the prompt handle relevance.

**Why a second LLM call for memory extraction?**
Mem0's auto-extraction via `add(messages)` stores facts without category metadata, breaking our LIFO enforcement system. Instead, after each reply we make a lightweight Gemini call to extract and categorize facts explicitly — every memory in Mem0 has a `metadata.category` tag.

**Why LIFO after adding, not before?**
If we enforced the cap before adding and the add then failed, we'd have deleted a memory for nothing. Adding first means the new memory is always safe — we only evict if the cap is genuinely exceeded.

**Why is the CLI stateless toward the API?**
The CLI owns session history and sends it with every request. The API never stores session state server-side. This keeps the API stateless and horizontally scalable — any instance can serve any request.

**Known gap — unauthenticated memory endpoints:**
`GET` and `DELETE /memories/{user_id}` are currently open. In production these would sit behind authentication to prevent one user accessing another's memories.

---

## License

@Aditya Malhotra [https://www.linkedin.com/in/adityam12/]