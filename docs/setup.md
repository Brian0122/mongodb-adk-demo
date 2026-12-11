# Setup

[한국어](ko/setup.md) · [Quick start](../README.en.md#quick-start) · [Demo walkthrough](demo.md)

## Local environment

- Python 3.11–3.15 and [`uv`](https://docs.astral.sh/uv/).
- Run `uv sync --extra dev` from the repository root.
- Copy the [environment variable template](../.env.example) to `.env` and set your values.
- Never commit `.env`, API keys, or connection credentials.

| Variable | Purpose | Default / requirement |
|---|---|---|
| `GEMINI_API_KEY` | Gemini Developer API authentication | Required |
| `GEMINI_MODEL` | Response generation model | `gemini-3.5-flash-lite` |
| `DEMO_THEME` | Startup theme: `bungeoppang` or `hongdoubing` | `bungeoppang` |
| `MONGODB_URI` | Atlas connection URI | Required |
| `MONGODB_DATABASE` | Shared database for seeds, sessions, and domain data | `bungeo_demo` |
| `GOOGLE_MAPS_API_KEY` | Address and regional reference-point lookup | Required for location lookup |

## Gemini

- Obtain an API key from [Google AI Studio](https://aistudio.google.com/app/apikey).
- The Google Gen AI SDK reads `GEMINI_API_KEY` to access the Gemini Developer API.
- No separate ADK credential object or Google Cloud service account authentication is required.

## Google Maps

- Link a billing account to a Google Cloud project and enable the **Geocoding API**.
- Set `GOOGLE_MAPS_API_KEY` separately from the Gemini key.
- Restrict the key to the Geocoding API and configure request quotas.
- Usage beyond the free allowance may incur charges. Check [usage and billing](https://developers.google.com/maps/documentation/geocoding/usage-and-billing) and [pricing](https://developers.google.com/maps/billing-and-pricing/pricing).

The application uses geocoding for region/address searches and to save coordinates for new stalls. Existing stall coordinates are preserved unless a new location description is explicitly supplied. Failed lookups, partial matches, and multiple results produce errors; the application does not substitute guessed coordinates.

The default theme requests Korean results with a Korea region bias. The [Taiwan theme](demo-taiwan.md) requests English results with a Taiwan region bias.

## MongoDB Atlas

- MongoDB 8.0 or later, with support for `$rankFusion`.
- A project that supports Atlas Search, Vector Search, and Voyage AI Automated Embedding.
- A database user with read/write access to the demo database and permission to create indexes.
- The runtime environment's IP address allowed in the Atlas network access list.
- Transaction support for saving a visit and updating its stall together.

Atlas `autoEmbed` embeds both documents and queries using `voyage-4`. The application does not need `VOYAGE_API_KEY` or store embedding arrays in documents.

### Indexes created by the seed command

| Collection | Index | Purpose |
|---|---|---|
| `stalls` | `location_2dsphere` | Distance-based location queries |
| `stalls` | `stalls_search_index` | Full-text search over `search_text` |
| `stalls` | `stalls_vector_index` | Voyage automatic embedding and vector search over `search_text`, with an `is_demo` filter |
| `visits` | `user_visit_time_filling` | User, timestamp, and filling lookups |

ADK's SessionService manages the session and event indexes.

- The seed command checks existing search index names and definitions and raises an error if it finds an incompatible definition.
- Search indexes and embeddings are created and updated asynchronously. Check both READY status and whether the documents are actually searchable.
- Switching venues reuses the same database and indexes. See the [reset procedure](demo.md#resetting-and-switching-venues).

## Data handling

- Use a dedicated demo database and fictional data.
- Session events may contain user prompts and tool results. Do not enter personal information or private addresses.
- Geocoding requests contain only the location description, not the full conversation or visit/preference documents.
- Resolved coordinates, the input description, and attribution are saved in stall documents and may also appear in session events through tool results.
- Attribute location lookups to Google Maps. Distinguish distances from regional reference points from the user's GPS position or a verified stall location.
- Before storing or using coordinates beyond this demo, review the [Geocoding API policies](https://developers.google.com/maps/documentation/geocoding/policies) and applicable storage terms.

## Integration version

`google-adk[mongodb]` is pinned to `2.15.0`. Its MongoDB integration is experimental in this version, and Atlas Automated Embedding is a Preview feature. Before presenting, recheck session restoration, search visibility, and API access in the actual project.

- [ADK MongoDB integration README](https://github.com/google/adk-python/blob/v2.15.0/src/google/adk/integrations/mongodb/README.md)
- [MongoDB Google ADK getting-started guide](https://www.mongodb.com/docs/atlas/ai-integrations/google-adk/get-started/)
