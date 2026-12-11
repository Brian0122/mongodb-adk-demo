# Taiwan talk: hongdoubing memory demo

[Project](../README.en.md) · [Setup](setup.md) · [Memory model](memory.md) · [Tools](tools.md)

An English-language hongdoubing (Taiwanese wheel cake) variant of the bungeoppang demo. The memory implementation is shared; the agent's language, food vocabulary, geocoding settings, and seed data change.

## Venue and presentation

- **Venue:** National Taiwan University, Liberal Arts Teaching Hall (國立臺灣大學 博雅教學館).
- **Venue map:** [Google Maps](https://goo.gl/maps/EnuJJw5RSkM2).
- **Query location:** `National Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan`.

The seed uses Google's building reference point, `[121.5367001, 25.0188448]` in GeoJSON longitude/latitude order. It is not a surveyed south-entrance location. The other seed coordinates are also Google Maps public-landmark reference points. All stalls, visits, ratings, and queue times are fictional.

Suggested 40-minute presentation:

| Minutes | Content |
|---|---|
| 0–6 | Meet the agent and explain why it needs memory |
| 6–10 | Short-term and long-term memory; semantic, episodic, and procedural memory |
| 10–12 | Memory design: lifecycle, creation rules, and preference updates |
| 12–15 | MongoDB for agent memory: documents, integrated retrieval, Voyage AI models, and Automated Embedding |
| 15–18 | MongoDB's Google ADK integration and application-defined memory design |
| 18–24 | Map the agent's questions to memory stores and retrieval methods |
| 24–36 | Live chat alongside MongoDB documents: write, restore, retrieve, and search |
| 36–37 | Demo repository and code invitation |
| 37–40 | Questions |

This is a presentation, not an attendee installation exercise. Use a fresh session to illustrate missing conversation context, not as evidence that the whole application has no memory: long-term retrieval tools are already enabled. CRUD describes management operations; it is not another memory taxonomy. The demo supports preference removal, but does not implement a general memory-deletion tool or a separate procedural-memory store.

## Prepare the demo

Follow [setup](setup.md) for credentials. Stop existing ADK Web, terminal, and Streamlit processes before switching themes. Run the following in one terminal from the repository root:

```bash
uv sync --extra dev
export DEMO_THEME=hongdoubing
uv run python -m bungeo_agent.seed_data --venue taipei --reset
```

**`--reset` deletes existing demo domain data, sessions, and events.** Use only a dedicated demo database. It preserves indexes and unrelated collections; see the [exact deletion scope](demo.md#resetting-and-switching-venues). Reusing the database avoids allocating another pair of Atlas search indexes.

Wait for both search indexes to be READY **and for Taiwan documents to be searchable**. Index status alone does not confirm that reseeded documents have replaced the previous dataset in search results.

```bash
uv run adk web \
  --session_service_uri=bungeo-mongodb://sessions \
  dev/adk_web
```

Open [ADK Web](http://127.0.0.1:8000/dev-ui/) and select `boongeo_web`. Internal package, app, and agent identifiers retain their original names. The agent introduces itself as **Wheel Cake Guide** and answers in English.

Keep `DEMO_THEME=hongdoubing` set in every process accessing this demo, including the terminal runner. Alternatively, set it in `.env` before starting processes. There is no in-chat theme switch. Do not mix Korean and Taiwan datasets or restore conversations from a different theme.

### Initial data

Five stalls, six visits, and one profile:

| Role | Fictional stall | Approximate distance from the hall | Characteristics |
|---|---|---|---|
| Closest | NTU Liberal Arts Hall Wheel Cakes | 0 m | Custard, thick and fluffy batter |
| Search and visit-history target | Gongguan Station Crispy Wheel Cakes | 635 m | Custard/red bean, thin crackly shell, filling to the edges |
| Short-wait alternative | NTU Main Gate Taro Wheel Cakes | 360 m | Taro, soft batter, fictional three-minute wait |
| Long-wait comparison | Taipower Building Station Wheel Cakes | 796 m | Custard/red bean, fictional twenty-minute wait |
| Outside-radius comparison | CKS Memorial Hall Red Bean Wheel Cakes | 2,490 m | Red bean; excluded by a 1.5 km radius |

Distances are straight-line distances between reference points, not walking distances or distances to verified stalls. Station coordinates do not identify specific exits.

- Visits: three at Gongguan, two at the main gate, one at the hall.
- Visit ages: 3, 5, 10, 12, 15, and 20 days when seeded.
- Last-seven-days custard result: one Gongguan visit, three days before seeding.
- Initial preferences: red bean and crisp texture; no head/tail bite-order preference.
- Filling IDs: `custard`, `red_bean`, and `taro`; English display names are accepted as input.
- [Seed file](../src/bungeo_agent/data/seed_taipei.json).

## Live walkthrough

Use the same Web user for sessions A and B. Domain documents use the fixed user `demo-user`, independently of the Web session's user ID. Keep ADK Web's Events and State views and MongoDB collection queries available.

### 1. Save temporary constraints and search nearby

Start session A:

> I'm at National Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan. I'd like custard wheel cakes today. Remember this location and filling for this conversation, and find stalls within 1.5 km.

- **Tools:** `remember_context`, then `find_nearby_stalls`.
- **State:** `working_context` contains the location and `filling: "custard"`.
- **Results:** three custard stalls; the hall stall is nearest.
- **Unchanged:** the saved red bean preference. Today's constraint is not a lasting preference.

In MongoDB, decode the JSON string in `sessions.state`. In `events`, decode `event_data` to inspect calls and results. These are storage choices of the ADK MongoDB integration, not a requirement that every collection use JSON strings.

### 2. Report a stall without inventing a visit

> I heard about a stall called "NTU Main Gate Evening Wheel Cakes" in Da'an District, Taipei. Its location is National Taiwan University Main Gate, Taipei, Taiwan. Apparently it sells taro wheel cakes. I want to try it, but I haven't been there. Save this information.

- **Tool:** `record_stall`.
- **`stalls`:** six documents; the new stall has `taro`, coordinates, Google Maps attribution, and a report note with `source_type: "report"`.
- **Unchanged:** six visits and the red bean preference.

Then read it back:

> Keep the same hall as the reference point, but look for taro instead of custard within 1.5 km. Remember that change for this conversation.

- **Tools:** `remember_context`, then `find_nearby_stalls`.
- **Results:** the seeded taro stall and the newly reported evening stall.
- **State:** filling becomes `taro`; the hall location remains.

### 3. Record an actual visit

> I just visited "NTU Main Gate Evening Wheel Cakes" in Da'an District, Taipei. I had taro wheel cakes and give them 5 out of 5. The shell was crisp, with thick mashed taro right up to the edges. The owner wore a bright yellow apron.

- **Tool:** `record_visit`.
- **`visits`:** seven documents; the new one has `filling: "taro"`, rating 5, the note, and session A's `source_session_id`.
- **Link:** its `stall_id` matches the stall registered in step 2.
- **`stalls`:** still six documents; the report remains and a visit note is added. `search_text` includes the new notes.
- **Unchanged:** preferences. Liking one visit is not automatically a confirmed lasting preference.

### 4. Update a confirmed preference

> Taro is now one of my favorite fillings. Add it to my preferences and keep red bean.

- **Tool:** `update_preference`.
- **`profiles`:** `preferences.favorite_fillings` contains `red_bean` and `taro`; `source_session_ids` includes A.

Optional correction to demonstrate removal:

> Actually, remove red bean from my favorite fillings. Keep taro.

The same tool uses `action: "remove"`. If you run this correction, expect only taro in subsequent preference answers; the visit history stays unchanged.

### 5. Restore the conversation

Save session A's ID, refresh the page, and select A again. Check the restored messages and State, then ask:

> What filling did I first say I wanted in this conversation?

Expected: **custard**, even though the latest working constraint is taro. Check the saved conversation events rather than treating this as a visit-history query.

### 6. Read long-term memory in a new conversation

Create session B for the same Web user. Do not paste session A's conversation.

| Prompt | Tool | Expected result |
|---|---|---|
| Where did I have custard wheel cakes in the last seven days? | `find_recent_visit` | Gongguan Station Crispy Wheel Cakes |
| Which wheel cake stall did I visit most in the last 30 days? | `summarize_visits` | Gongguan: three; seeded main-gate taro stall: two; hall and evening stall: one each |
| What are my favorite fillings? | `get_user_preferences` | Red bean and taro, or only taro if the optional correction was run |
| Show my taro wheel cake visits from the last seven days. | `find_recent_visit` | The seeded main-gate visit and the new evening-stall visit |

Session B starts without A's `working_context`, but can read the same long-term documents.

### 7. Compare retrieval methods

> Use mongodb_hybrid_search to find wheel cakes with a thin shell that crackles like a cracker and custard right up to the edges.

Inspect `mongodb_hybrid_search` results for **Gongguan Station Crispy Wheel Cakes**. Then:

> Use mongodb_vector_search for the same description this time.

Compare results, not just the final prose. Hybrid search combines full-text and vector retrieval with `$rankFusion`; vector search uses semantic similarity. Rankings may vary, and neither replaces exact filling or distance constraints.

Finish by combining memories:

> Check my saved preferences and recommend taro wheel cakes within 1.5 km of National Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan. I'd prefer a short wait. Check my recent visits as well. If a stall has no queue information, say so.

Check that the agent uses saved preferences, geospatial results, and visit history as relevant. The seeded main-gate taro stall has a short-wait note; the evening stall has a new visit but no verified queue time. Queue notes are fictional, not live information.

New notes become searchable asynchronously. Verify writes immediately with document queries or geospatial search; wait for index propagation before searching their text.

## Rehearsal and reset

- Rehearse all prompts with the selected Gemini model before the talk; tool selection and wording are model-dependent.
- If Gemini returns a temporary 503 after a tool call, inspect the saved documents and Events before retrying. A failed final answer does not mean the preceding write was rolled back.
- For a repeatable opening, stop the app, rerun the Taiwan reset command, verify search visibility, and restart.
- To return to Korea, stop the app, set `DEMO_THEME=bungeoppang`, and follow the [Seoul/Incheon reset instructions](demo.md#resetting-and-switching-venues). Resetting restores initial seed data, not previous conversations.
- The optional Streamlit helper retains its Korean UI and is not part of this English presentation.
