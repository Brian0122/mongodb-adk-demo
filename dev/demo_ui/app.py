"""Presenter UI for the Taiwan (hongdoubing) talk.

Standalone Streamlit page: chat on the left, live memory panels on the right
(map, MongoDB documents, tool trace). It only *uses* the core package
(`bungeo_agent`) and never modifies it; ADK Web keeps working unchanged.

Run from the repository root:
    uv run --extra streamlit streamlit run dev/demo_ui/app.py
"""

import atexit
import json
import queue
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pydeck as pdk
import streamlit as st
from google.genai import types

ROOT = Path(__file__).resolve().parents[2]
# Reuse the existing persistent event loop helper without copying it.
sys.path.insert(0, str(ROOT / "dev" / "streamlit"))
from async_loop import AsyncLoop  # noqa: E402

from bungeo_agent.conversation import (  # noqa: E402
    create_session,
    messages_from_session,
    resume_session,
    runner_for_session,
)
from bungeo_agent.database import APP_NAME, DEMO_USER_ID  # noqa: E402
from bungeo_agent.runtime import AgentRuntime, create_runtime  # noqa: E402
from bungeo_agent.themes import get_theme  # noqa: E402

VENUE = {"name": "NTU Liberal Arts Teaching Hall", "lat": 25.0188448, "lng": 121.5367001}
COLLECTIONS = ("stalls", "visits", "profiles", "sessions", "events")
# LeafyGreen palette bases: yellow, red, purple; gray for unknown.
FILLING_COLORS = {
    "custard": [255, 192, 16],
    "red_bean": [219, 48, 48],
    "taro": [180, 90, 242],
}
DEFAULT_COLOR = [136, 147, 151]
CHIP_TEXT = {"custard": "#001E2B"}  # dark text on yellow for contrast

DEMO_PROMPTS_EN = [
    ("1", "I'm at National Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan. "
          "I'd like custard wheel cakes today. Remember this location and filling for this "
          "conversation, and find stalls within 1.5 km."),
    ("2a", "I heard about a stall called \"NTU Main Gate Evening Wheel Cakes\" in Da'an District, "
           "Taipei. Its location is National Taiwan University Main Gate, Taipei, Taiwan. "
           "Apparently it sells taro wheel cakes. I want to try it, but I haven't been there. "
           "Save this information."),
    ("2b", "Keep the same hall as the reference point, but look for taro instead of custard "
           "within 1.5 km. Remember that change for this conversation."),
    ("3", "I just visited \"NTU Main Gate Evening Wheel Cakes\" in Da'an District, Taipei. "
          "I had taro wheel cakes and give them 5 out of 5. The shell was crisp, with thick "
          "mashed taro right up to the edges. The owner wore a bright yellow apron."),
    ("4", "Taro is now one of my favorite fillings. Add it to my preferences and keep red bean."),
    ("5", "What filling did I first say I wanted in this conversation?"),
    ("6a", "Where did I have custard wheel cakes in the last seven days?"),
    ("6b", "Which wheel cake stall did I visit most in the last 30 days?"),
    ("6c", "What are my favorite fillings?"),
    ("6d", "Show my taro wheel cake visits from the last seven days."),
    ("7a", "Use mongodb_hybrid_search to find wheel cakes with a thin shell that crackles like "
           "a cracker and custard right up to the edges."),
    ("7b", "Use mongodb_vector_search for the same description this time."),
    ("7c", "Check my saved preferences and recommend taro wheel cakes within 1.5 km of National "
           "Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan. I'd prefer a short "
           "wait. Check my recent visits as well. If a stall has no queue information, say so."),
]

# For DEMO_THEME=hongdoubing_zh. Place names are ones Google Maps resolves without a
# partial match (e.g. 「國立臺灣大學正門」 is rejected), so step 2 uses 總圖書館.
DEMO_PROMPTS_ZH = [
    ("1", "我在國立臺灣大學博雅教學館，今天想吃卡士達紅豆餅。請在這段對話中記住這個地點和口味，"
          "並幫我找 1.5 公里內的攤位。"),
    ("2a", "我聽說臺北市大安區有一家「台大總圖晚間紅豆餅」，位置在國立臺灣大學總圖書館，好像有賣芋頭紅豆餅。"
           "我想去吃吃看，但還沒去過。請幫我把這個資訊存起來。"),
    ("2b", "一樣以博雅教學館為參考點，但改找 1.5 公里內的芋頭口味，不要卡士達。請在這段對話中記住這個變更。"),
    ("3", "我剛去了臺北市大安區的「台大總圖晚間紅豆餅」，吃了芋頭口味，給 5 分（滿分 5 分）。"
          "外皮酥脆，濃厚的芋泥一路包到邊邊。老闆穿著亮黃色的圍裙。"),
    ("4", "芋頭現在是我最喜歡的口味之一，請加到我的偏好裡，紅豆也保留。"),
    ("5", "在這段對話中，我一開始說想吃什麼口味？"),
    ("6a", "我最近七天在哪裡吃過卡士達紅豆餅？"),
    ("6b", "最近 30 天我最常去哪一家紅豆餅？"),
    ("6c", "我最喜歡哪些口味？"),
    ("6d", "列出我最近七天吃芋頭紅豆餅的紀錄。"),
    ("7a", "用 mongodb_hybrid_search 找外皮薄脆像餅乾、卡士達一路包到邊邊的紅豆餅。"),
    ("7b", "這次改用 mongodb_vector_search 搜尋同樣的描述。"),
    ("7c", "參考我儲存的偏好，推薦國立臺灣大學博雅教學館 1.5 公里內的芋頭紅豆餅，我希望排隊短一點。"
           "也請參考我最近的造訪紀錄。如果某家攤位沒有排隊資訊，請直接告訴我。"),
]

TEXT = {
    "zh": {
        "title": "紅豆餅記憶 Agent",
        "subtitle": "對話、記憶、檢索，即時可視化",
        "session": "對話 Session",
        "new_chat": "開新對話",
        "resume": "用 Session ID 載入",
        "pick_session": "選擇對話",
        "pick_placeholder": "選一段過去的對話…",
        "pick_hint": "● 為目前對話；選取後自動載入。ADK Web 開的對話也會列出。",
        "turns": " 輪",
        "empty_session": "（尚未開始）",
        "load": "載入",
        "not_found": "找不到這個 Session。",
        "loaded": "已載入 Session，可以接著聊。",
        "prompts": "Demo 提示詞",
        "prompts_hint": "點一下直接送出",
        "lang": "介面語言",
        "chat": "對話",
        "chat_placeholder": "問問紅豆餅小幫手…",
        "thinking": "Gemini 思考中…",
        "calls_tool": "呼叫工具",
        "tool_done": "完成",
        "done": "回答完成",
        "failed": "回答失敗",
        "map": "地圖",
        "memory": "記憶",
        "trace": "工具軌跡",
        "radius": "搜尋半徑（公尺）",
        "map_caption": "🟡 卡士達　🔴 紅豆　🟣 芋頭　◎ 白框＝對話中新增　🔵 短期記憶中的地點　綠色圓圈＝搜尋範圍",
        "counts": "MongoDB 文件數（與上一輪相比）",
        "short_term": "短期記憶 · Session state",
        "short_term_hint": "只存在這段對話（sessions.state.working_context）",
        "long_term": "長期記憶 · 偏好（profiles）",
        "episodic": "長期記憶 · 造訪紀錄（visits）",
        "empty_context": "尚未記住任何暫時條件。",
        "no_trace": "還沒有工具呼叫。",
        "args": "參數",
        "result": "回傳結果",
        "this_session": "本對話寫入",
        "days_ago": "天前",
        "init_failed": "初始化失敗",
        "theme_warning": "目前 DEMO_THEME 不是 hongdoubing / hongdoubing_zh，這個介面是為台灣場次設計的。",
        "fictional": "所有攤位、造訪、排隊時間皆為虛構資料。",
    },
    "en": {
        "title": "Wheel Cake Memory Agent",
        "subtitle": "Conversation, memory and retrieval — live",
        "session": "Session",
        "new_chat": "New conversation",
        "resume": "Load by session ID",
        "pick_session": "Pick a conversation",
        "pick_placeholder": "Choose a past conversation…",
        "pick_hint": "● marks the current one; selecting loads it. ADK Web sessions are listed too.",
        "turns": " turns",
        "empty_session": "(not started)",
        "load": "Load",
        "not_found": "Session not found.",
        "loaded": "Session restored. Continue the conversation.",
        "prompts": "Demo prompts",
        "prompts_hint": "Click to send",
        "lang": "UI language",
        "chat": "Conversation",
        "chat_placeholder": "Ask the wheel cake assistant…",
        "thinking": "Gemini is thinking…",
        "calls_tool": "calling tool",
        "tool_done": "done",
        "done": "Answered",
        "failed": "Failed",
        "map": "Map",
        "memory": "Memory",
        "trace": "Tool trace",
        "radius": "Search radius (m)",
        "map_caption": "🟡 custard  🔴 red bean  🟣 taro  ◎ white ring = added in conversation  🔵 short-term location  green circle = search radius",
        "counts": "MongoDB documents (vs. previous turn)",
        "short_term": "Short-term memory · session state",
        "short_term_hint": "Lives only in this conversation (sessions.state.working_context)",
        "long_term": "Long-term memory · preferences (profiles)",
        "episodic": "Long-term memory · visits",
        "empty_context": "No temporary constraints remembered yet.",
        "no_trace": "No tool calls yet.",
        "args": "Arguments",
        "result": "Result",
        "this_session": "written this session",
        "days_ago": "days ago",
        "init_failed": "Initialization failed",
        "theme_warning": "DEMO_THEME is not hongdoubing / hongdoubing_zh; this UI is designed for the Taiwan talk.",
        "fictional": "All stalls, visits and queue times are fictional.",
    },
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Source+Serif+4:wght@500;600&display=swap');
/* MongoDB brand palette (LeafyGreen): Slate Blue #001E2B, Spring Green #00ED64,
   Forest Green #00684A, Evergreen #023430, Mist #E3FCF7. Brand fonts are licensed,
   so similar open fonts are used as stand-ins. */
html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"], button, input, textarea {
  font-family: "Euclid Circular A", "DM Sans", -apple-system, "PingFang TC", "Noto Sans TC", sans-serif;
}
.block-container {padding-top: 4rem; padding-bottom: 1rem; max-width: 1500px;}
.mdb-hero {background: linear-gradient(120deg, #023430 0%, #001E2B 70%); border: 1px solid #3D4F58; border-radius: 16px; padding: 18px 26px 16px 26px; margin-bottom: 14px;
           border-bottom: 4px solid #00ED64;}
.mdb-eyebrow {color: #00ED64; font-size: 0.78rem; font-weight: 700; letter-spacing: 0.12em;
              text-transform: uppercase;}
.mdb-title {color: #FFFFFF; font-family: "MongoDB Value Serif", "Source Serif 4", Georgia, "PingFang TC", serif;
            font-size: 2rem; font-weight: 600; line-height: 1.25; margin: 2px 0 2px 0;}
.mdb-sub {color: #C1C7C6; font-size: 0.95rem;}
h4 {color: #FFFFFF;}
.chip {display:inline-block; padding: 2px 12px; margin: 2px 4px 2px 0; border-radius: 999px;
       font-size: 0.85rem; font-weight: 500;}
.panel-title {font-weight: 700; color: #71F6BA; margin: 0.8rem 0 0.1rem 0;}
.panel-hint {color: #889397; font-size: 0.8rem; margin-bottom: 0.3rem;}
.tool-pill {font-family: "Source Code Pro", ui-monospace, monospace; background: #023430; color: #00ED64;
            border: 1px solid #00A35C; padding: 1px 8px; border-radius: 6px; font-size: 0.85rem;}
[data-testid="stMetric"] {background: #112733; border: 1px solid #3D4F58; border-left: 4px solid #00ED64;
                          border-radius: 10px; padding: 6px 12px;}
[data-testid="stMetricLabel"] {color: #889397;}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {color: #00ED64;}
</style>
"""


# ---------- resources ----------

@st.cache_resource
def get_async_loop() -> AsyncLoop:
    loop = AsyncLoop()
    atexit.register(loop.close)
    return loop


@st.cache_resource
def get_runtime() -> AgentRuntime:
    return create_runtime()


def t(key: str) -> str:
    return TEXT[st.session_state.get("lang", "zh")][key]


def db(runtime: AgentRuntime):
    return runtime.client[runtime.database_name]


# ---------- session handling ----------

def _reset_view_state() -> None:
    st.session_state.messages = []
    st.session_state.trace = []
    st.session_state.prev_counts = None


def new_session(runtime: AgentRuntime) -> None:
    session = get_async_loop().run(create_session(runtime))
    st.session_state.session_id = session.id
    st.session_state.session_app_name = session.app_name
    st.session_state.session_user_id = session.user_id
    _reset_view_state()


def load_state(runtime: AgentRuntime) -> dict[str, Any]:
    session = get_async_loop().run(
        runtime.session_service.get_session(
            app_name=st.session_state.session_app_name,
            user_id=st.session_state.session_user_id,
            session_id=st.session_state.session_id,
        )
    )
    return dict(session.state) if session else {}


def switch_to_session(runtime: AgentRuntime, session_id: str) -> bool:
    """Load an existing session (any app scope, e.g. ADK Web's) into the view."""
    try:
        session = get_async_loop().run(resume_session(runtime, session_id))
    except ValueError as error:
        st.error(str(error))
        return False
    if session is None:
        st.error(t("not_found"))
        return False
    st.session_state.session_id = session.id
    st.session_state.session_app_name = session.app_name
    st.session_state.session_user_id = session.user_id
    _reset_view_state()
    st.session_state.messages = messages_from_session(session)
    return True


def _first_text(event_data: str) -> str:
    try:
        parts = json.loads(event_data).get("content", {}).get("parts", [])
    except (ValueError, AttributeError):
        return ""
    return "".join(part.get("text") or "" for part in parts).strip()


def list_recent_sessions(runtime: AgentRuntime, limit: int = 30) -> list[dict[str, Any]]:
    """Recent sessions with their first user message, newest first.

    Two queries in total: sessions, then one aggregation over events. Empty
    sessions (no user message yet) are hidden except the current one.
    """
    database = db(runtime)
    docs = list(database["sessions"].find(
        {}, {"_id": 0, "id": 1, "app_name": 1, "update_time": 1},
    ).sort("update_time", -1).limit(limit))
    user_text = {"$regex": '"role":"user"'}
    has_text = {"$regex": '"parts":\\[\\{"text"'}
    summary = {
        row["_id"]: row
        for row in database["events"].aggregate([
            {"$match": {"session_id": {"$in": [d["id"] for d in docs]},
                        "$and": [{"event_data": user_text}, {"event_data": has_text}]}},
            {"$sort": {"timestamp": 1}},
            {"$group": {"_id": "$session_id", "first": {"$first": "$event_data"},
                        "turns": {"$sum": 1}}},
        ])
    }
    sessions = []
    for doc in docs:
        info = summary.get(doc["id"])
        if info is None and doc["id"] != st.session_state.get("session_id"):
            continue
        when = datetime.fromtimestamp(doc.get("update_time") or 0).strftime("%m/%d %H:%M")
        source = "ADK Web" if doc.get("app_name") != APP_NAME else "Demo UI"
        if info:
            text = _first_text(info["first"])
            preview = text[:28] + ("…" if len(text) > 28 else "")
            label = f"{when} · {source} · {info['turns']}{t('turns')} · {preview}"
        else:
            label = f"{when} · {source} · {t('empty_session')}"
        sessions.append({"id": doc["id"], "label": label})
    return sessions


# ---------- agent turn (own loop so we can capture tool results) ----------

async def _run_turn(runner, session_id: str, user_id: str, prompt: str, progress: queue.Queue):
    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    calls: list[dict[str, Any]] = []
    pending: dict[str, dict[str, Any]] = {}
    answer = ""
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=message):
        if event.content is None:
            continue
        for part in event.content.parts:
            if part.function_call is not None:
                call = {
                    "name": part.function_call.name,
                    "args": dict(part.function_call.args or {}),
                    "response": None,
                    "started": time.perf_counter(),
                    "elapsed": None,
                }
                calls.append(call)
                pending[call["name"]] = call
                progress.put(("call", call["name"]))
            if part.function_response is not None:
                call = pending.pop(part.function_response.name, None)
                if call is not None:
                    call["response"] = part.function_response.response
                    call["elapsed"] = time.perf_counter() - call["started"]
                    progress.put(("done", call["name"]))
        if event.is_final_response():
            answer = "".join(p.text or "" for p in event.content.parts if p.text is not None)
    return answer, calls


def run_prompt(runtime: AgentRuntime, prompt: str, chat_box) -> bool:
    """Run one turn; return True on success (caller reruns), False to keep the error visible."""
    st.session_state.prev_counts = collection_counts(runtime)
    st.session_state.messages.append({"role": "user", "content": prompt})
    with chat_box:
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            progress: queue.Queue = queue.Queue()
            started = time.perf_counter()
            with st.status(t("thinking"), expanded=True) as status:
                try:
                    future = get_async_loop().submit(
                        _run_turn(
                            runner_for_session(runtime, st.session_state.session_app_name),
                            st.session_state.session_id,
                            st.session_state.session_user_id,
                            prompt,
                            progress,
                        )
                    )
                    while not future.done() or not progress.empty():
                        try:
                            kind, name = progress.get(timeout=0.1)
                        except queue.Empty:
                            continue
                        if kind == "call":
                            st.markdown(f"→ {t('calls_tool')} <span class='tool-pill'>{name}</span>",
                                        unsafe_allow_html=True)
                            status.update(label=f"{t('calls_tool')} {name}…")
                        else:
                            st.markdown(f"✓ <span class='tool-pill'>{name}</span> {t('tool_done')}",
                                        unsafe_allow_html=True)
                    answer, calls = future.result()
                except Exception as error:  # surface errors in the UI, keep session usable
                    status.update(label=t("failed"), state="error")
                    st.error(str(error))
                    st.session_state.trace.append({"prompt": prompt, "calls": [], "error": str(error)})
                    return False
                status.update(label=f"{t('done')} · {time.perf_counter() - started:.1f}s",
                              state="complete", expanded=False)
            st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
    for call in calls:
        call.pop("started", None)
    st.session_state.trace.append({"prompt": prompt, "calls": calls})
    return True


# ---------- data for panels ----------

def collection_counts(runtime: AgentRuntime) -> dict[str, int]:
    database = db(runtime)
    return {name: database[name].count_documents({}) for name in COLLECTIONS}


def _color(stall: dict[str, Any]) -> list[int]:
    offerings = stall.get("offerings") or []
    filling = offerings[0].get("filling") if offerings else None
    return FILLING_COLORS.get(filling, DEFAULT_COLOR)


def render_map(runtime: AgentRuntime, state: dict[str, Any]) -> None:
    radius = st.slider(t("radius"), 500, 3000, 1500, 100)
    stalls = list(db(runtime)["stalls"].find(
        {"location": {"$exists": True}},
        {"name": 1, "location": 1, "offerings": 1, "queue_note": 1, "data_source": 1},
    ))
    points = []
    for stall in stalls:
        lng, lat = stall["location"]["coordinates"]
        points.append({
            "name": stall["name"],
            "lat": lat,
            "lng": lng,
            "color": _color(stall),
            "fillings": ", ".join(o.get("label") or o.get("filling", "") for o in stall.get("offerings", [])),
            "queue": stall.get("queue_note") or "—",
            "is_new": stall.get("data_source") != "seed",
        })

    context = state.get("working_context") or {}
    center = VENUE
    if context.get("latitude") is not None and context.get("longitude") is not None:
        center = {"name": context.get("location_description", ""), "lat": context["latitude"],
                  "lng": context["longitude"]}

    layers = [
        pdk.Layer("ScatterplotLayer", data=[center], get_position="[lng, lat]", get_radius=radius,
                  radius_units="meters", stroked=True, filled=True, get_fill_color=[0, 237, 100, 30],
                  get_line_color=[0, 104, 74, 230], line_width_min_pixels=2),
        pdk.Layer("ScatterplotLayer", data=[p for p in points if p["is_new"]],
                  get_position="[lng, lat]", get_radius=45, radius_min_pixels=13, stroked=True,
                  filled=False, get_line_color=[255, 255, 255], line_width_min_pixels=3),
        pdk.Layer("ScatterplotLayer", data=points, get_position="[lng, lat]", get_radius=35,
                  radius_min_pixels=8, get_fill_color="color", pickable=True, stroked=True,
                  get_line_color=[255, 255, 255], line_width_min_pixels=1),
        pdk.Layer("TextLayer", data=points, get_position="[lng, lat]", get_text="name", get_size=12,
                  get_color=[0, 30, 43], get_pixel_offset=[0, -18], get_alignment_baseline="'bottom'"),
    ]
    if center is not VENUE:
        layers.append(pdk.Layer("ScatterplotLayer", data=[center], get_position="[lng, lat]",
                                get_radius=20, radius_min_pixels=6, get_fill_color=[1, 107, 248]))
    deck = pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=VENUE["lat"], longitude=VENUE["lng"], zoom=13.4),
        map_style="light",
        tooltip={"html": "<b>{name}</b><br/>{fillings}<br/><i>{queue}</i>"},
    )
    st.pydeck_chart(deck, height=470)
    st.caption(t("map_caption"))


def render_memory(runtime: AgentRuntime, state: dict[str, Any]) -> None:
    counts = collection_counts(runtime)
    prev = st.session_state.get("prev_counts")
    st.markdown(f"<div class='panel-title'>{t('counts')}</div>", unsafe_allow_html=True)
    for col, name in zip(st.columns(len(COLLECTIONS)), COLLECTIONS):
        delta = counts[name] - prev[name] if prev else None
        col.metric(name, counts[name], delta=delta if delta else None)

    st.markdown(f"<div class='panel-title'>{t('short_term')}</div>"
                f"<div class='panel-hint'>{t('short_term_hint')}</div>", unsafe_allow_html=True)
    context = state.get("working_context")
    if context:
        st.code(json.dumps(context, ensure_ascii=False, indent=2, default=str), language="json")
    else:
        st.caption(t("empty_context"))

    st.markdown(f"<div class='panel-title'>{t('long_term')}</div>", unsafe_allow_html=True)
    profile = db(runtime)["profiles"].find_one({"_id": DEMO_USER_ID}) or {}
    prefs = profile.get("preferences", {})
    chips = []
    for filling in prefs.get("favorite_fillings", []):
        rgb = FILLING_COLORS.get(filling, DEFAULT_COLOR)
        fg = CHIP_TEXT.get(filling, "#FFFFFF")
        chips.append(f"<span class='chip' style='background:rgb({rgb[0]},{rgb[1]},{rgb[2]});color:{fg}'>"
                     f"{filling}</span>")
    for texture in prefs.get("preferred_texture", []):
        chips.append(f"<span class='chip' style='background:#023430;color:#71F6BA;border:1px solid #00A35C'>{texture}</span>")
    st.markdown(" ".join(chips) or "—", unsafe_allow_html=True)

    st.markdown(f"<div class='panel-title'>{t('episodic')}</div>", unsafe_allow_html=True)
    now = datetime.now(timezone.utc)
    rows = []
    for visit in db(runtime)["visits"].find({"user_id": DEMO_USER_ID}).sort("visited_at", -1).limit(10):
        visited = visit.get("visited_at")
        if isinstance(visited, datetime) and visited.tzinfo is None:
            visited = visited.replace(tzinfo=timezone.utc)
        ago = f"{(now - visited).days} {t('days_ago')}" if isinstance(visited, datetime) else ""
        is_new = visit.get("source_session_id") == st.session_state.session_id
        rows.append({
            "": "🆕" if is_new else "",
            "stall": visit.get("stall_name"),
            "filling": visit.get("filling"),
            "rating": "★" * int(visit.get("rating") or 0),
            "when": ago,
            "note": visit.get("note", ""),
        })
    st.dataframe(rows, hide_index=True, width="stretch")


def render_trace() -> None:
    trace = st.session_state.get("trace", [])
    if not trace:
        st.caption(t("no_trace"))
        return
    for index, turn in reversed(list(enumerate(trace, start=1))):
        st.markdown(f"**#{index}** — {turn['prompt'][:110]}{'…' if len(turn['prompt']) > 110 else ''}")
        if turn.get("error"):
            st.error(turn["error"])
        for call in turn["calls"]:
            elapsed = f" · {call['elapsed']:.1f}s" if call.get("elapsed") else ""
            with st.expander(f"🔧 {call['name']}{elapsed}"):
                st.markdown(f"**{t('args')}**")
                st.code(json.dumps(call["args"], ensure_ascii=False, indent=2, default=str), language="json")
                st.markdown(f"**{t('result')}**")
                st.code(json.dumps(call["response"], ensure_ascii=False, indent=2, default=str)[:6000],
                        language="json")
        st.divider()


# ---------- layout ----------

def render_sidebar(runtime: AgentRuntime) -> None:
    with st.sidebar:
        st.radio(t("lang"), ["zh", "en"], key="lang", horizontal=True,
                 format_func=lambda v: "繁體中文" if v == "zh" else "English")
        st.subheader(t("session"))
        st.code(st.session_state.session_id, language=None)
        if st.button(t("new_chat"), width="stretch"):
            new_session(runtime)
            st.rerun()
        sessions = list_recent_sessions(runtime)
        ids = [item["id"] for item in sessions]
        labels = {item["id"]: item["label"] for item in sessions}
        current = st.session_state.session_id
        picked = st.selectbox(
            t("pick_session"), ids,
            index=ids.index(current) if current in ids else None,
            format_func=lambda sid: ("● " if sid == current else "") + labels[sid],
            placeholder=t("pick_placeholder"),
            key=f"pick-{current}",  # fresh widget per current session, so it never lags behind
        )
        if picked and picked != current:
            if switch_to_session(runtime, picked):
                st.rerun()
        st.caption(t("pick_hint"))
        with st.expander(t("resume")):
            resume_id = st.text_input("Session ID", key="resume_id")
            if st.button(t("load")) and resume_id.strip():
                if switch_to_session(runtime, resume_id.strip()):
                    st.rerun()

        st.subheader(t("prompts"))
        st.caption(t("prompts_hint"))
        prompts = DEMO_PROMPTS_ZH if get_theme().name == "hongdoubing_zh" else DEMO_PROMPTS_EN
        for step, prompt in prompts:
            label = f"{step} · {prompt[:46 if prompt.isascii() else 24]}…"
            if st.button(label, key=f"prompt-{step}", help=prompt, width="stretch"):
                st.session_state.pending_prompt = prompt
        st.caption(t("fictional"))


def main() -> None:
    st.set_page_config(page_title="Wheel Cake Memory Agent", page_icon="🥮", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.session_state.setdefault("lang", "zh")

    try:
        runtime = get_runtime()
        if "session_id" not in st.session_state:
            new_session(runtime)
    except Exception as error:
        st.error(f"{t('init_failed')}: {error}")
        st.stop()
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("trace", [])

    render_sidebar(runtime)
    st.markdown(
        "<div class='mdb-hero'><div class='mdb-eyebrow'>Google ADK · Gemini · MongoDB Atlas</div>"
        f"<div class='mdb-title'>🥮 {t('title')}</div><div class='mdb-sub'>{t('subtitle')}</div></div>",
        unsafe_allow_html=True,
    )
    if get_theme().name not in {"hongdoubing", "hongdoubing_zh"}:
        st.warning(t("theme_warning"))

    left, right = st.columns([5, 6], gap="large")
    with left:
        st.markdown(f"#### {t('chat')}")
        chat_box = st.container(height=640)
        with chat_box:
            for message in st.session_state.messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
        typed = st.chat_input(t("chat_placeholder"))
        prompt = typed or st.session_state.pop("pending_prompt", None)
        if prompt and run_prompt(runtime, prompt, chat_box):
            st.rerun()

    with right:
        state = load_state(runtime)
        tab_map, tab_memory, tab_trace = st.tabs([f"🗺️ {t('map')}", f"🧠 {t('memory')}", f"🔧 {t('trace')}"])
        with tab_map:
            render_map(runtime, state)
        with tab_memory:
            render_memory(runtime, state)
        with tab_trace:
            render_trace()


main()
