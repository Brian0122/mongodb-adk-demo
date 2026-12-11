# 紅豆餅記憶 Agent：MongoDB × Google ADK Demo

[English](README.en.md) · [한국어](README.ko.md)

文件（英文）：[Setup](docs/setup.md) · [記憶模型](docs/memory.md) · [Tools](docs/tools.md) · [開發說明](docs/development.md)

用 Google ADK、Gemini 和 MongoDB Atlas 做的 agent 記憶 demo。Agent 會記得你去過哪些紅豆餅攤、給幾分、喜歡什麼口味，換一段新對話也不會忘記。

本專案 fork 自 [mongodb-developer/mongodb-adk-demo-bungeoppang](https://github.com/mongodb-developer/mongodb-adk-demo-bungeoppang)（韓國鯛魚燒版），加上台灣的中文資料與 Demo UI。

這份文件以**全中文版**（`DEMO_THEME=hongdoubing_zh`）為主，從安裝到啟動照順序做即可。啟動後，Demo UI 側欄有現成的中文提示詞可以直接點。

> 所有攤位、造訪紀錄、評分與排隊時間皆為虛構。

## 1. 需求

- Python 3.11–3.15 與 [`uv`](https://docs.astral.sh/uv/)
- MongoDB Atlas 8.0 以上，並支援 Search、Vector Search 與 Voyage AI Automated Embedding
- Gemini API key：在 [Google AI Studio](https://aistudio.google.com/app/apikey) 申請
- Google Maps API key：Google Cloud 專案要綁定帳單，並啟用 **Geocoding API**

Atlas 還需要：

- 一個資料庫使用者，對 demo 資料庫有讀寫權限，並能建立索引
- 把你目前的 IP 加進 Network Access 允許清單

不需要 `VOYAGE_API_KEY`，向量由 Atlas 自動產生。

## 2. 安裝與設定

```bash
git clone https://github.com/Brian0122/mongodb-adk-demo.git
cd mongodb-adk-demo
uv sync --extra dev --extra streamlit
cp .env.example .env
```

編輯 `.env`：

| 變數 | 填什麼 |
|---|---|
| `GEMINI_API_KEY` | Gemini API key |
| `GEMINI_MODEL` | 可維持預設值 |
| `DEMO_THEME` | **改成 `hongdoubing_zh`**（範本預設是韓國版 `bungeoppang`） |
| `GOOGLE_MAPS_API_KEY` | Google Maps API key |
| `MONGODB_URI` | Atlas 連線字串 |
| `MONGODB_DATABASE` | demo 專用的資料庫名稱，不要和其他專案共用 |

`.env` 已列入 `.gitignore`，請勿 commit。

## 3. 匯入資料

```bash
uv run python -m bungeo_agent.seed_data --venue taipei_zh
```

這會匯入 5 個攤位、6 筆造訪紀錄和 1 份偏好，並建立索引。

第一次執行時，到 Atlas 等 `stalls_vector_index` 和 `stalls_search_index` 都變成 **READY**。READY 之後，資料可能還要再等一下才搜尋得到。

## 4. 啟動

兩種介面共用同一個資料庫，擇一或同時開都可以。

### Demo UI（建議）

```bash
uv run --extra streamlit streamlit run dev/demo_ui/app.py
```

打開 <http://localhost:8501>。

| 區塊 | 用途 |
|---|---|
| 側欄「選擇對話」 | 開新對話，或直接挑選過去的對話還原，ADK Web 開的也會列出 |
| 側欄提示詞按鈕 | 依 demo 步驟排列，點一下直接送出 |
| 對話 | 和 agent 聊天，並顯示正在呼叫的工具 |
| 🗺️ 地圖 | 攤位位置、口味與搜尋範圍 |
| 🧠 記憶 | 各 collection 的文件數變化、短期記憶、偏好與造訪紀錄 |
| 🔧 工具軌跡 | 每一輪呼叫了哪些工具，以及參數和回傳結果 |

### ADK Web

```bash
uv run adk web \
  --session_service_uri=bungeo-mongodb://sessions \
  dev/adk_web
```

打開 <http://127.0.0.1:8000/dev-ui/>，選擇 `boongeo_web`。

Demo UI 是獨立的介面，沒有改動 ADK Web，隨時可以換回來用。

## 5. 重置資料

```bash
DEMO_THEME=hongdoubing_zh uv run python -m bungeo_agent.seed_data --venue taipei_zh --reset
```

**`--reset` 會刪除所有對話、造訪紀錄、偏好和攤位，再重新匯入，無法復原。** 只能用在 demo 專用資料庫。

重置後請重新整理瀏覽器，開一段新對話。

**Demo 當天一定要重置一次。** 造訪日期是從匯入當下往回算的，資料放久了，「最近七天在哪裡吃過卡士達」就會查不到。

## 6. 切換版本

| 版本 | `DEMO_THEME` | `--venue` |
|---|---|---|
| 全中文版 | `hongdoubing_zh` | `taipei_zh` |
| 台灣英文版 | `hongdoubing` | `taipei` |
| 韓國版 | `bungeoppang` | `seoul` 或 `incheon` |

1. 停掉正在跑的介面。
2. 修改 `.env` 的 `DEMO_THEME`。
3. 用對應的 `--venue` 加上 `--reset` 重新匯入。
4. 重新啟動。

不同版本的資料不要混用。Demo UI 是為台灣場次設計的，韓國版請用 ADK Web。

## 7. 測試

```bash
uv run --extra dev pytest
```

## 常見問題

**`Venue ... is not supported by DEMO_THEME=...`**
`DEMO_THEME` 和 `--venue` 不成對，請對照上一節的表格。

**連不上 MongoDB**
先確認目前的 IP 在 Atlas 允許清單裡，換了網路（例如到會場）要重新加。再檢查 `MONGODB_URI` 的帳號密碼。

**搜尋沒有結果，或找不到剛寫入的內容**
搜尋索引和向量是非同步更新的，稍等再試。要立刻確認有沒有寫入，請直接看 Atlas 的文件或 Demo UI 的「記憶」分頁。

**地點查詢失敗**
程式會拒絕 Google Maps「部分比對」的結果，地名要寫完整。`國立臺灣大學博雅教學館`、`國立臺灣大學總圖書館` 實測可用；`捷運公館站`、`國立臺灣大學正門` 會失敗。

**問「附近」就出錯**
第一次詢問時要說出地點，例如「我在國立臺灣大學博雅教學館」。沒有地點時，工具會直接報錯，那一輪回答會中斷。

**問「幫我找某口味」後，偏好被改了**
Gemini 有時會把「想找」當成「喜歡」而寫入偏好。發生時可以請它把偏好移除，或重置資料。

**8501 已被占用**
可能已經有一個 Demo UI 在跑。先停掉它，或在啟動指令最後加上 `--server.port 8502`。
