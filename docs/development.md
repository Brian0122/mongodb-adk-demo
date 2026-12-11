# Development

[한국어](ko/development.md)

## Source layout

The application is a single package, with modules for entrypoints, conversation handling, domain tools, and external integrations.

| Path | Responsibility |
|---|---|
| [`src/bungeo_agent/agent.py`](../src/bungeo_agent/agent.py) | Agent instructions, tool registration, and search-restriction callback |
| [`tools.py`](../src/bungeo_agent/tools.py) | Visit, preference, working-context, stall-report, and geospatial tools |
| [`stall_memory.py`](../src/bungeo_agent/stall_memory.py) | Stall identification, location resolution before writes, recent-note subset, and search-text updates |
| [`geocoding.py`](../src/bungeo_agent/geocoding.py) | Google Maps requests, response validation, and error handling |
| [`themes.py`](../src/bungeo_agent/themes.py) | Startup theme, filling vocabulary, supported preferences, and geocoding locale |
| [`database.py`](../src/bungeo_agent/database.py) | MongoDB client/database access and demo app/user IDs |
| [`runtime.py`](../src/bungeo_agent/runtime.py) | Agent, SessionService, and Runner construction |
| [`conversation.py`](../src/bungeo_agent/conversation.py) | Session creation/restoration, restored chat messages, and turn execution |
| [`mongodb_session_serialization.py`](../src/bungeo_agent/mongodb_session_serialization.py) | Readable Korean JSON serialization for ADK state |
| [`runner.py`](../src/bungeo_agent/runner.py) | Terminal entrypoint |
| [`seed_data.py`](../src/bungeo_agent/seed_data.py), [`data/`](../src/bungeo_agent/data) | Venue-specific seeds and resets, search/domain index management |
| [`dev/adk_web/`](../dev/adk_web) | ADK Web app and MongoDB session-service registration |
| [`tests/`](../tests) | Tool, session, geocoding, seed, and serialization tests |

## Entrypoints and session scopes

- ADK agent name: `boongeo_agent`.
- ADK Web app/session scope: `boongeo_web`.
- New Streamlit/terminal sessions: app `boongeo_app`, user `demo-user`.
- Python package: `bungeo_agent`.
- Shared database setting: `MONGODB_DATABASE`.

ADK Web is the main UI. It creates SessionService through the `bungeo-mongodb` factory in `services.py`. The terminal uses `create_runtime`. Both use the same agent and MongoDB configuration.

The terminal and optional Streamlit UI look up a session's original app/user scope before resuming it with a matching Runner. Sessions saved under the former `bungeo_web` and `bungeo_agent` names retain their original scope. An ID that matches multiple scopes is rejected as ambiguous; a missing ID produces an error.

## Demo themes

`DEMO_THEME` selects `bungeoppang` (default: Korean, Seoul/Incheon) or `hongdoubing` (English, Taipei) before starting a process. Seed selection defaults to the theme's first venue; explicitly incompatible venues fail before database access.

Themes share the memory schema, tools, indexes, and internal app/agent names. Hongdoubing supports custard, red bean, and taro, without bite-order preferences. The [Taiwan walkthrough](demo-taiwan.md) covers switching datasets. Restart processes and reset the dedicated demo data when switching; there is no per-session selector or cross-theme data isolation.

## Optional Streamlit session restoration

This auxiliary UI restores and continues a conversation by session ID outside ADK Web. It calls the core runtime and conversation functions rather than defining its own agent or persistence logic.

- [`dev/streamlit/app.py`](../dev/streamlit/app.py): rendering, user input, and progress display.
- [`dev/streamlit/async_loop.py`](../dev/streamlit/async_loop.py): a persistent event loop across Streamlit reruns.
- The UI code is outside the core distribution; its dependency is installed with the optional `streamlit` extra.
- Use the same `.env` and `MONGODB_DATABASE` as ADK Web to access its sessions.

Run from the repository root:

```bash
uv run --extra streamlit streamlit run dev/streamlit/app.py
```

## Implementation constraints

- Keep question-specific tools rather than replacing long-term retrieval with a single generic memory search. See the [memory model](memory.md) and [tool boundaries](tools.md).
- Keep visit and stall writes in the `record_visit` transaction; resolve locations outside that transaction.
- Share stall-update and search-text logic between completed visits and reports about unvisited stalls.
- Use `$literal` so user input is not interpreted as an expression in MongoDB update pipelines.
- Apply search restrictions to the actual Toolset names, including the `mongodb_` prefix.
- The override of SessionService's private `_dumps_state` function is ADK-version-dependent. When upgrading, check serialization tests and actual session restoration.
- The auxiliary Streamlit UI reuses a dedicated event loop rather than creating one with `asyncio.run` on every rerun.
- Domain tools use the fixed user `demo-user`. Authentication and authorization for a multi-user service are not implemented.

## Validation

```bash
uv run pytest
uv run python -m bungeo_agent.runner --help
uv run python -m bungeo_agent.seed_data --help
```

Unit tests replace external API and database access with test doubles. Validate actual Gemini, Google Maps, and Atlas behavior separately using the [demo prompts and database checks](demo.md).

## References

- [ADK MongoDB integration source and documentation](https://github.com/google/adk-python/tree/v2.15.0/src/google/adk/integrations/mongodb)
- [MongoDB integration announcement](https://www.mongodb.com/company/blog/product-release-announcements/introducing-mongodb-google-adk-integration-durable-memory-agent-state)

## Documentation languages

- Traditional Chinese (Taiwan): root `README.md`.
- English: `README.en.md` and `docs/*.md`.
- Korean: `README.ko.md` and matching filenames under `docs/ko/`.
- Scenario-specific guides, such as the Taiwan walkthrough, can be English-only. Language directories distinguish translations, not themes.
- Keep commands, schemas, tool names, limits, and deletion warnings aligned, and retain each page's language-switch link.
- Do not translate stall names, addresses, field names, or code values in sample data; they must remain recognizable in the actual dataset.
