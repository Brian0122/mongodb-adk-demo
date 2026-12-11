# 台灣場次：紅豆餅記憶 Agent Demo 腳本

[English](../demo-taiwan.md) · [專案說明](../../README.md) · [Setup](../setup.md) · [記憶模型](../memory.md) · [Tools](../tools.md)

這是 bungeoppang（韓國鯛魚燒）demo 的台灣英文版：記憶實作完全相同，只換了 agent 的回答語言、食物詞彙、地理編碼設定與種子資料。

> **語言說明：** Agent 以英文回答，提示詞（prompt）請照原文英文貼上；每段下方附上中文翻譯，方便講者口頭說明。攤位名稱、Collection、欄位名稱維持英文原文。

> **要用全中文版？** 安裝與啟動請看[台灣版執行說明](README.md)，提示詞請看本文最後的[全中文版](#全中文版demo_themehongdoubing_zh)。以下主流程的指令與資料以英文版為準。

## 場地與簡報

- **場地：** 國立臺灣大學 博雅教學館（National Taiwan University, Liberal Arts Teaching Hall）
- **場地地圖：** [Google Maps](https://goo.gl/maps/EnuJJw5RSkM2)
- **查詢用地點：** `National Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan`

種子資料使用 Google 的建物參考點 `[121.5367001, 25.0188448]`（GeoJSON 經度/緯度順序），並非實測的南側入口位置。其他座標也都是 Google Maps 公開地標參考點。**所有攤位、造訪紀錄、評分與排隊時間皆為虛構。**

建議 40 分鐘流程：

| 時間（分） | 內容 |
|---|---|
| 0–6 | 認識 agent，說明為什麼它需要記憶 |
| 6–10 | 短期與長期記憶；語意（semantic）、情節（episodic）、程序（procedural）記憶 |
| 10–12 | 記憶設計：生命週期、建立規則、偏好更新 |
| 12–15 | 用 MongoDB 做 agent 記憶：文件模型、整合式檢索、Voyage AI 模型、Automated Embedding |
| 15–18 | MongoDB 的 Google ADK 整合，以及由應用程式定義的記憶設計 |
| 18–24 | 把 agent 會遇到的問題對應到記憶儲存與檢索方式 |
| 24–36 | **現場對話 + 同步看 MongoDB 文件：寫入、還原、檢索、搜尋** |
| 36–37 | Demo repo 與程式碼介紹 |
| 37–40 | Q&A |

這是簡報演示，不是讓觀眾動手安裝的工作坊。開新對話是為了說明「沒有這段對話的上下文」，而不是證明整個應用沒有記憶——長期記憶檢索工具一直都是開著的。CRUD 指的是管理操作，不是另一種記憶分類。Demo 支援移除偏好，但沒有實作通用的記憶刪除工具，也沒有獨立的程序記憶儲存區。

## 上台前準備

### 快速檢查清單

- [ ] `.env` 已設定 `GEMINI_API_KEY`、`MONGODB_URI`、`MONGODB_DATABASE`、`GOOGLE_MAPS_API_KEY`，且 `DEMO_THEME=hongdoubing`
- [ ] 已執行台北重置匯入（見下方指令）
- [ ] `stalls_vector_index` 與 `stalls_search_index` 皆為 READY，**且**台灣資料已能被搜尋到
- [ ] ADK Web 已啟動，選擇 `boongeo_web`，agent 自稱 **Wheel Cake Guide** 並以英文回答
- [ ] 上台前先問一題暖機（第一次向量查詢與模型呼叫較慢）
- [ ] 另開 MongoDB 視窗（Atlas Data Explorer 或 Compass），準備查看 `stalls`、`visits`、`profiles`、`sessions`、`events`

### 指令

請先停掉既有的 ADK Web、終端機與 Streamlit 程序，再於 repo 根目錄執行：

```bash
uv sync --extra dev
export DEMO_THEME=hongdoubing
uv run python -m bungeo_agent.seed_data --venue taipei --reset
```

**`--reset` 會刪除既有的 demo 資料，包含 sessions 與 events。** 只能用在 demo 專用資料庫。它會保留索引與無關的 collection，詳見[刪除範圍](../demo.md#resetting-and-switching-venues)。沿用同一個資料庫可避免再多建立一組 Atlas 搜尋索引。

等兩個搜尋索引都變成 READY，**並確認台灣資料已可搜尋**。索引狀態是 READY 不代表重新匯入的資料已經取代舊資料出現在搜尋結果中。

```bash
uv run adk web \
  --session_service_uri=bungeo-mongodb://sessions \
  dev/adk_web
```

打開 [ADK Web](http://127.0.0.1:8000/dev-ui/) 並選擇 `boongeo_web`。內部的套件、app、agent 識別名稱沿用原本的命名。

所有存取這個 demo 的程序（包含終端機 runner）都要設定 `DEMO_THEME=hongdoubing`，或直接寫在 `.env`。對話中無法切換主題。不要混用韓國與台灣資料，也不要還原不同主題的對話。

### 初始資料

5 個攤位、6 筆造訪紀錄、1 份使用者偏好：

| 角色 | 虛構攤位 | 距博雅館（約） | 特色 |
|---|---|---|---|
| 最近 | NTU Liberal Arts Hall Wheel Cakes | 0 m | 卡士達，餅皮厚實蓬鬆 |
| 搜尋與造訪紀錄目標 | Gongguan Station Crispy Wheel Cakes | 635 m | 卡士達／紅豆，餅皮薄脆，餡料包到邊 |
| 短排隊選項 | NTU Main Gate Taro Wheel Cakes | 360 m | 芋頭，餅皮軟，虛構排隊 3 分鐘 |
| 長排隊對照 | Taipower Building Station Wheel Cakes | 796 m | 卡士達／紅豆，虛構排隊 20 分鐘 |
| 範圍外對照 | CKS Memorial Hall Red Bean Wheel Cakes | 2,490 m | 紅豆；1.5 km 範圍外會被排除 |

距離是參考點之間的直線距離，不是步行距離，也不是實際攤位位置。捷運站座標不代表特定出口。

- 造訪紀錄：公館 3 次、校門口 2 次、博雅館 1 次
- 造訪時間：匯入當下的 3、5、10、12、15、20 天前
- 「最近 7 天的卡士達」結果：一筆公館造訪（匯入前 3 天）
- 初始偏好：紅豆、酥脆口感；沒有「先咬頭或尾」的偏好
- 口味 ID：`custard`（卡士達）、`red_bean`（紅豆）、`taro`（芋頭）；也接受英文顯示名稱
- [種子資料檔](../../src/bungeo_agent/data/seed_taipei.json)

## 現場 Demo 流程

Session A 與 B 請使用同一個 Web 使用者。領域資料固定使用 `demo-user`，與 Web session 的 user ID 無關。請保持 ADK Web 的 **Events** 與 **State** 面板，以及 MongoDB 查詢視窗隨時可切換。

### 1. 記住暫時條件並搜尋附近攤位

開啟 session A，貼上：

```text
I'm at National Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan. I'd like custard wheel cakes today. Remember this location and filling for this conversation, and find stalls within 1.5 km.
```

> 中譯：我在台大博雅教學館，今天想吃卡士達紅豆餅。請在這段對話中記住這個地點和口味，並找出 1.5 公里內的攤位。

- **工具：** `remember_context` → `find_nearby_stalls`
- **State：** `working_context` 包含地點與 `filling: "custard"`
- **結果：** 3 間卡士達攤位，博雅館那間最近
- **不變：** 已存的紅豆偏好。今天的條件只是暫時的，不是長期偏好

**講者重點：** 這是短期記憶（session state）。在 MongoDB 中，`sessions.state` 是 JSON 字串需解碼；`events` 中的 `event_data` 解碼後可看到工具呼叫與結果。這是 ADK MongoDB 整合的儲存方式，不代表每個 collection 都必須用 JSON 字串。

### 2. 回報攤位，但不捏造造訪紀錄

```text
I heard about a stall called "NTU Main Gate Evening Wheel Cakes" in Da'an District, Taipei. Its location is National Taiwan University Main Gate, Taipei, Taiwan. Apparently it sells taro wheel cakes. I want to try it, but I haven't been there. Save this information.
```

> 中譯：我聽說大安區有一間叫「NTU Main Gate Evening Wheel Cakes」的攤位，位置在台大校門口，好像有賣芋頭紅豆餅。我想去吃吃看，但還沒去過。請把這個資訊存起來。

- **工具：** `record_stall`（會呼叫 Google Maps 取得座標）
- **`stalls`：** 變成 6 筆；新攤位有 `taro`、座標、Google Maps 出處，以及 `source_type: "report"` 的回報備註
- **不變：** 造訪紀錄仍是 6 筆，紅豆偏好不變

**講者重點：** 「聽說」≠「去過」，agent 不會自己編一筆造訪紀錄。

接著讀回來確認：

```text
Keep the same hall as the reference point, but look for taro instead of custard within 1.5 km. Remember that change for this conversation.
```

> 中譯：一樣以博雅館為參考點，但改找 1.5 公里內的芋頭口味，而不是卡士達。請在這段對話中記住這個變更。

- **工具：** `remember_context` → `find_nearby_stalls`
- **結果：** 種子資料中的芋頭攤位 + 剛回報的晚間攤位
- **State：** filling 變成 `taro`，地點維持博雅館

### 3. 記錄實際造訪

```text
I just visited "NTU Main Gate Evening Wheel Cakes" in Da'an District, Taipei. I had taro wheel cakes and give them 5 out of 5. The shell was crisp, with thick mashed taro right up to the edges. The owner wore a bright yellow apron.
```

> 中譯：我剛去了大安區的「NTU Main Gate Evening Wheel Cakes」，吃了芋頭紅豆餅，給 5 分（滿分 5 分）。外皮酥脆，濃厚的芋泥一路包到邊邊。老闆穿著亮黃色圍裙。

- **工具：** `record_visit`
- **`visits`：** 變成 7 筆；新的一筆有 `filling: "taro"`、評分 5、備註，以及 session A 的 `source_session_id`
- **關聯：** 它的 `stall_id` 對應到步驟 2 登記的攤位
- **`stalls`：** 仍是 6 筆；回報備註保留，並新增造訪備註，`search_text` 也包含新備註
- **不變：** 偏好。喜歡一次造訪不等於確認了長期偏好

**講者重點：** 這是情節記憶（episodic）——「什麼時候、在哪裡、發生了什麼」。

### 4. 更新已確認的偏好

```text
Taro is now one of my favorite fillings. Add it to my preferences and keep red bean.
```

> 中譯：芋頭現在是我最喜歡的口味之一，請加到我的偏好裡，紅豆也保留。

- **工具：** `update_preference`
- **`profiles`：** `preferences.favorite_fillings` 包含 `red_bean` 與 `taro`；`source_session_ids` 包含 A

（選用）示範移除：

```text
Actually, remove red bean from my favorite fillings. Keep taro.
```

> 中譯：其實請把紅豆從我最喜歡的口味中移除，保留芋頭。

同一個工具會使用 `action: "remove"`。執行後，之後的偏好回答只會有芋頭；造訪紀錄不受影響。

**講者重點：** 這是語意記憶（semantic）——使用者明確確認後才寫入長期偏好。

### 5. 還原對話

記下 session A 的 ID，重新整理頁面，再選回 session A。確認訊息與 State 都已還原，然後問：

```text
What filling did I first say I wanted in this conversation?
```

> 中譯：在這段對話中，我一開始說想吃什麼口味？

預期答案：**custard（卡士達）**，即使目前的工作條件已經是芋頭。這題要從已儲存的對話 events 回答，而不是查造訪紀錄。

**講者重點：** 對話存在 MongoDB，所以重新整理、甚至重啟 app 都能接續。

### 6. 在新對話中讀取長期記憶

用同一個 Web 使用者建立 session B。**不要**貼上 session A 的對話內容。

| 提示詞 | 中譯 | 工具 | 預期結果 |
|---|---|---|---|
| `Where did I have custard wheel cakes in the last seven days?` | 我最近 7 天在哪裡吃過卡士達紅豆餅？ | `find_recent_visit` | Gongguan Station Crispy Wheel Cakes |
| `Which wheel cake stall did I visit most in the last 30 days?` | 最近 30 天我最常去哪一間？ | `summarize_visits` | 公館 3 次；校門口芋頭攤 2 次；博雅館與晚間攤位各 1 次 |
| `What are my favorite fillings?` | 我最喜歡哪些口味？ | `get_user_preferences` | 紅豆與芋頭（若做了選用的移除，則只有芋頭） |
| `Show my taro wheel cake visits from the last seven days.` | 列出我最近 7 天吃芋頭紅豆餅的紀錄。 | `find_recent_visit` | 種子資料的校門口造訪 + 新的晚間攤位造訪 |

Session B 沒有 A 的 `working_context`，但讀得到相同的長期記憶文件。

### 7. 比較檢索方式

```text
Use mongodb_hybrid_search to find wheel cakes with a thin shell that crackles like a cracker and custard right up to the edges.
```

> 中譯：用 mongodb_hybrid_search 找出外皮薄脆像餅乾、卡士達一路包到邊的紅豆餅。

在 `mongodb_hybrid_search` 結果中找 **Gongguan Station Crispy Wheel Cakes**。接著：

```text
Use mongodb_vector_search for the same description this time.
```

> 中譯：這次改用 mongodb_vector_search 搜尋同樣的描述。

請比較工具回傳的結果，而不只是最後的文字回答。Hybrid search 透過 `$rankFusion` 結合全文與向量檢索；vector search 則依語意相似度排序。排名可能會變動，兩者都無法取代「口味」或「距離」這類精確條件。

最後綜合各種記憶：

```text
Check my saved preferences and recommend taro wheel cakes within 1.5 km of National Taiwan University Liberal Arts Teaching Hall, Taipei, Taiwan. I'd prefer a short wait. Check my recent visits as well. If a stall has no queue information, say so.
```

> 中譯：參考我儲存的偏好，推薦台大博雅教學館 1.5 公里內的芋頭紅豆餅，我希望排隊短一點。也請參考我最近的造訪紀錄。如果某間攤位沒有排隊資訊，請直接說明。

確認 agent 有適當運用已存偏好、地理查詢結果與造訪紀錄。種子資料中的校門口芋頭攤有「短排隊」備註；晚間攤位有新造訪但沒有經過確認的排隊時間。排隊資訊皆為虛構，不是即時資料。

新備註會以非同步方式變成可搜尋。寫入後請立即用文件查詢或地理查詢確認；全文／向量搜尋要等索引同步後才查得到。

## 彩排與重置

- 上台前用選定的 Gemini 模型把所有提示詞彩排一遍；工具選擇與用詞會因模型而異。
- 若 Gemini 在工具呼叫後回傳暫時性的 503，先檢查已儲存的文件與 Events 再重試。最終回答失敗不代表前面的寫入被回滾。
- 要讓開場可重複：停掉 app → 重新執行台灣重置指令 → 確認可搜尋 → 重新啟動。
- 要切回韓國版：停掉 app，設定 `DEMO_THEME=bungeoppang`，並依照[首爾／仁川重置說明](../demo.md#resetting-and-switching-venues)操作。重置只會恢復初始種子資料，不會恢復先前的對話。
- 選用的 Streamlit 輔助介面仍是韓文 UI，不屬於這場英文簡報的一部分。

## 全中文版（`DEMO_THEME=hongdoubing_zh`）

與英文版使用相同的記憶實作、工具、索引與座標；差別在於種子資料全為繁體中文、agent（**紅豆餅小幫手**）以繁體中文回答，地理編碼使用 `zh-TW`。英文版不受影響，隨時可切回。

### 切換與匯入

```bash
export DEMO_THEME=hongdoubing_zh
uv run python -m bungeo_agent.seed_data --venue taipei_zh --reset
```

（或把 `.env` 中的 `DEMO_THEME` 改為 `hongdoubing_zh`。）切回英文版：停掉 app，改回 `DEMO_THEME=hongdoubing`，再執行 `--venue taipei --reset`。兩種資料不要混用。

啟動方式不變：ADK Web 或 `uv run --extra streamlit streamlit run dev/demo_ui/app.py`（側欄提示詞按鈕會自動換成中文）。

### 初始資料（與英文版一一對應）

| 角色 | 攤位 | 距博雅館 | 口味 |
|---|---|---|---|
| 最近 | 台大博雅館紅豆餅 | 0 m | 卡士達 |
| 搜尋與造訪紀錄目標 | 公館站脆皮紅豆餅 | 635 m | 卡士達／紅豆 |
| 短排隊選項 | 台大正門芋頭紅豆餅 | 360 m | 芋頭 |
| 長排隊對照 | 台電大樓站紅豆餅 | 796 m | 卡士達／紅豆 |
| 範圍外對照 | 中正紀念堂紅豆餅 | 2,490 m | 紅豆 |

### 中文提示詞

| 步驟 | 提示詞 |
|---|---|
| 1 | 我在國立臺灣大學博雅教學館，今天想吃卡士達紅豆餅。請在這段對話中記住這個地點和口味，並幫我找 1.5 公里內的攤位。 |
| 2a | 我聽說臺北市大安區有一家「台大總圖晚間紅豆餅」，位置在國立臺灣大學總圖書館，好像有賣芋頭紅豆餅。我想去吃吃看，但還沒去過。請幫我把這個資訊存起來。 |
| 2b | 一樣以博雅教學館為參考點，但改找 1.5 公里內的芋頭口味，不要卡士達。請在這段對話中記住這個變更。 |
| 3 | 我剛去了臺北市大安區的「台大總圖晚間紅豆餅」，吃了芋頭口味，給 5 分（滿分 5 分）。外皮酥脆，濃厚的芋泥一路包到邊邊。老闆穿著亮黃色的圍裙。 |
| 4 | 芋頭現在是我最喜歡的口味之一，請加到我的偏好裡，紅豆也保留。 |
| 5 | 在這段對話中，我一開始說想吃什麼口味？（預期：卡士達） |
| 6 | 我最近七天在哪裡吃過卡士達紅豆餅？／最近 30 天我最常去哪一家紅豆餅？／我最喜歡哪些口味？／列出我最近七天吃芋頭紅豆餅的紀錄。 |
| 7 | 用 mongodb_hybrid_search 找外皮薄脆像餅乾、卡士達一路包到邊邊的紅豆餅。→ 這次改用 mongodb_vector_search 搜尋同樣的描述。→ 參考我儲存的偏好，推薦國立臺灣大學博雅教學館 1.5 公里內的芋頭紅豆餅，我希望排隊短一點。也請參考我最近的造訪紀錄。如果某家攤位沒有排隊資訊，請直接告訴我。 |

預期結果與英文版相同；唯一差異是步驟 2 的新攤位位於**總圖書館**（距博雅館約 430 m，仍在 1.5 km 內），而不是正門。

### 注意事項

- **地名要寫完整。** 程式會拒絕 Google Maps「部分比對」的結果。實測 `國立臺灣大學博雅教學館`、`台大博雅館`、`國立臺灣大學總圖書館` 可解析；`國立臺灣大學正門`、`捷運公館站`、`臺大傅鐘` 會被判定為部分比對而失敗。現場臨時問其他地點時，必要時改用英文地名。
- **全文搜尋對中文較粗略。** 共用的 `stalls_search_index` 使用預設分析器，中文會被切成單字，例如搜尋「紅豆」也會比對到所有名稱含「紅豆餅」的攤位。向量搜尋（Voyage `voyage-4`，多語言）不受影響。為了不影響英文版，沒有更改索引設定。
