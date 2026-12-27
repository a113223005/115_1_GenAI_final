# AI 使用紀錄｜智慧藥袋翻譯與用藥小幫手

- **使用工具**：Gemini（對話式 AI 程式開發助手）與 Copilot SDK（VS Code AI 開發助手）
- **共同做法**：每次請 AI 生成或修改程式碼前，先提供系統規格與防呆規則（不把金鑰寫進程式、工具白名單與參數檢查、預設離線模式、不隨意更動核心檢索邏輯），再分步驟請 AI 實作、檢查與除錯。

## 1 模組規劃與 RAG 衛教檢索建立

### 給 AI 的指令

> 建立 4 模組架構（`app.py`、`agent.py`、`rag_helper.py`、`med_search.py`）。先實作本地衛教文件 `data/guide.txt` 的讀取、以空白行分段、Embedding 向量快取與 cosine similarity 檢索函式，並包成工具 `search_local_guide`；同一題內查到相同段落沿用代號 `r1, r2...`。

### 組員檢查或修改

- 整理並貼入衛生福利部食品藥物管理署（`fda.gov.tw`）的通用衛教資料至 `data/guide.txt`（共 13 段，包含止痛藥與感冒藥五不原則等）。
- 確認 `data/guide.txt` 每段之間有空白行，並於前端顯示讀取到的段落數，確保 RAG 能正確切段。
- 確認向量快取存於 Streamlit 的 `session_state`，避免改欄位或展開區塊時重複計算 Embedding，產生額外 API 費用。

## 2 官方網站搜尋工具與藥袋照片辨識（Vision）

### 給 AI 的指令

> 實作 `med_search.py` 的官方網站搜尋工具 `search_official_side_effects`，限制網域僅允許台灣官方白名單（`fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw`），`scope` 必須為「用藥安全」。並在 `app.py` 加入藥袋照片辨識（Vision + Structured Outputs），萃取藥名、用途、服用方式、副作用與注意事項。

### 組員檢查或修改

- 加入預設「離線模擬模式（0 次 API）」，可在不消耗額度的情況下先測試介面與參數檢查規格。
- 設定單一 session 最多 `30` 次 API 請求上限，防止公開部署後額度被過度消耗。
- 確認金鑰只能從本機 `.env` 或 Streamlit Cloud Secrets 讀取，不會寫入程式碼或紀錄檔。

## 3 雙工具 Agent 迴圈與防呆守門員

### 給 AI 的指令

> 實作 `agent.py` 雙工具決策迴圈（最多 4 輪），整合 `search_local_guide` 與 `search_official_side_effects`。加入防呆守門員（單工具最多 2 次、重複動作攔截、參數驗證），最後輸出須符合固定 JSON Schema（含 `status`、`answer`、`source_ids`、`official_urls`），並產生 7 欄位執行紀錄表與 JSON 下載功能。

### 組員檢查或修改

- 在 `_validate_final_answer()` 中核對：若 `status="answered"`，必須至少包含一個本題實際查到的 `r1, r2...` 或合法的官方網址，否則自動降級為 `insufficient`，避免模型編造來源。
- 實測發現回答文字中偶爾會直接印出 `\n\n` 字串，已在前端顯示處以 `.replace("\\n", "\n")` 修正排版。
- 確認工具呼叫次數、重複呼叫攔截與官方網域白名單可依規格執行。

## 4 驗收測試、文件撰寫與雲端部署

### 本機與雲端情境驗收

1. 僅官方搜尋（「保力達 B是飲料嗎？」）→ 呼叫 `search_official_side_effects`，回傳 `answered`，紀錄於 `records/agent_record (7).json`。
2. 僅官方搜尋（「Acetaminophen 有什麼副作用與警語？」）→ 呼叫 `search_official_side_effects`，列出台灣官方網址，紀錄於 `records/agent_record (3).json`。
3. 雙工具整合（「忘記吃藥怎麼辦？另外 Acetaminophen 官方有什麼禁忌？」）→ 同時呼叫本地 RAG 與官方搜尋並整合回答，紀錄於 `records/agent_record (4).json`。
4. 無關問題攔截（「明天台北會下雨嗎？」）→ 0 次工具呼叫，直接回傳 `insufficient`，紀錄於 `records/agent_record (1).json`。

所有紀錄皆以 JSON 格式儲存於 `records/`，紀錄中不包含 API Key。

### 部署除錯紀錄

- 在 Streamlit Community Cloud 設定 Secrets 時，初次貼上出現 `Invalid format: please enter valid TOML.` 錯誤。
- 經確認後修正為標準 TOML 格式（例如 `變數名 = "值"`），並確認值沒有額外空格或引號錯誤，之後成功部署。
- 完成公開雲端網址（`https://docznmwm7zh3fhdjpnxazd.streamlit.app/`）部署，並以無痕視窗確認免登入可開啟。
- 部署後持續確認檔案路徑、套件需求與預設離線模式可在雲端正常使用。

## 5 哪些部分是 AI 寫的

| 部分 | 誰寫的 |
|---|---|
| `app.py`、`agent.py`、`rag_helper.py`、`med_search.py` | AI 依規格產生初稿，組員本機測試、除錯並調整提示與防呆邏輯 |
| `data/guide.txt` | 組員整理自台灣官方衛教資料（食藥署五不原則等） |
| `SPEC.md`、`README.md`、`AI使用紀錄.md`、`期末驗收表.md` | AI 協助產生架構與初稿，組員依實際測試結果、紀錄檔與部署資訊核對補齊 |
| `records/*.json` | 組員實際操作系統測試並下載存檔；AI 協助整理驗收表與紀錄說明 |
