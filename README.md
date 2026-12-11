# MongoDB ADK Demo: Bungeoppang Agent

[한국어](README.ko.md)

> "Where did I get that custard-filled bungeoppang on my way home from work last week?"

A simple question for a person, but a difficult one for an agent that forgets everything when a conversation ends.

In this hands-on workshop, you'll use Google ADK and Gemini to build an agent that remembers where you've eaten bungeoppang, how you rated it, and what you like. Bungeoppang is a Korean fish-shaped pastry, often filled with sweet red bean paste or custard. You'll explore agent memory along two axes: lifetime (short-term or long-term) and content (episodic, semantic, or procedural). Building on Google ADK's MongoDB integration, you'll connect memory to appropriate data models and retrieval methods: exact queries, hybrid search, geospatial queries, and aggregation.

All seeded stalls, visits, and queue times are fictional.

**Taiwan talk variant:** an [English-language hongdoubing demo](docs/demo-taiwan.md) with the same memory implementation, a dedicated Taipei dataset, and a presentation walkthrough.

**繁體中文：** [台灣版執行說明](docs/zh-TW/README.md)，包含全中文資料、Demo UI 與 [Demo 講稿](docs/zh-TW/demo-taiwan.md)。

## Requirements

- Python 3.11–3.15 and [`uv`](https://docs.astral.sh/uv/)
- A Gemini API key
- MongoDB Atlas 8.0+ with Search, Vector Search, and Voyage AI Automated Embedding
- A Google Maps Geocoding API key with billing enabled for address lookup

See [setup](docs/setup.md) for credentials, permissions, index requirements, and usage limits.

## Quick start

```bash
uv sync --extra dev
cp .env.example .env
```

Set `GEMINI_API_KEY`, `MONGODB_URI`, and `GOOGLE_MAPS_API_KEY` in `.env`, then seed the Seoul dataset:

```bash
uv run python -m bungeo_agent.seed_data --venue seoul
```

Wait for `stalls_vector_index` and `stalls_search_index` to become READY and for the seeded documents to appear in search.

```bash
uv run adk web \
  --session_service_uri=bungeo-mongodb://sessions \
  dev/adk_web
```

Open [ADK Web](http://127.0.0.1:8000/dev-ui/) and select `boongeo_web`.

## Terminal and tests

```bash
# Terminal: omit --session-id to start a new session; type exit to quit
uv run python -m bungeo_agent.runner --session-id <SESSION_ID>

# Tests
uv run pytest
```

ADK Web is the main UI. An optional [Streamlit session-restoration shell](docs/development.md#optional-streamlit-session-restoration) lives outside the core package and requires a separate extra.

## Documentation

- [Setup](docs/setup.md): Google/Atlas configuration and data handling
- [Memory model](docs/memory.md): collections, example documents, and persistence
- [Tools](docs/tools.md): inputs, target collections, and search behavior
- [Demo](docs/demo.md): Seoul/Incheon seeds, chat prompts, and database checks
- [Development](docs/development.md): source layout, entrypoints, and tests

Venue switching uses the same database and indexes. Follow the [demo reset instructions](docs/demo.md#resetting-and-switching-venues); `--reset` deletes demo data, including sessions and events.
