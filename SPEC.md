# 智慧藥袋翻譯與用藥小幫手 — 系統規格書（SPEC.md）

## 1. 專案目標與架構

本系統結合 **Vision（藥袋照片辨識）**、**RAG（本地衛教手冊檢索）**、**Official Web Search（台灣官方網站搜尋）** 與 **Agent（雙工具決策迴圈）**，協助使用者翻譯藥袋資訊，並在有明確來源依據的前提下回答用藥衛教與副作用問題。

### 4 模組系統架構
* **`app.py`**：Streamlit 前端介面、API 開關（預設離線 0 次 API）、藥袋照片辨識（Structured Outputs）、session 請求上限控制與 JSON 紀錄下載。
* **`med_search.py`**：台灣官方網站搜尋工具與防呆規格檢查模組（`build_med_search_task`、`search_official_side_effects`），限定網域為 `fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw`。
* **`rag_helper.py`**：本地衛教 RAG 檢索工具（`load_chunks`、`split_chunks`、`cosine_similarity`、`rank_chunks`、`embed_texts`、`search_local_guide`）。
* **`agent.py`**：雙工具決策大腦，負責最多 4 輪的 Agent 迴圈、防呆守門員（工具上限、重複動作攔截、參數驗證）、最終答案 JSON Schema 驗證與 7 欄位執行步驟紀錄。

---

## 2. 核心規格與輸出格式

### 2-1 最終回答 Structured Outputs（JSON Schema）
`agent.py` 強制要求模型在最後一輪輸出以下固定結構，並由 `_validate_final_answer()` 進行二次核對：

```json
{
  "status": "answered | insufficient",
  "answer": "回答內容（若 answered，末尾須包含衛教免責提醒）",
  "source_ids": ["r1", "r2"],
  "official_urls": ["[https://www.fda.gov.tw/](https://www.fda.gov.tw/)..."]
}
```

* **`status="answered"`**：必須至少包含一個本題**實際查到**的 `source_ids`（`r1, r2...`）或合法的 `official_urls`；否則系統會自動降級為 `insufficient`。
* **`status="insufficient"`**：無關問題（如天氣、股票）或查無足夠證據時使用，禁止編造醫療建議。

### 2-2 執行步驟紀錄（7 欄位）
每次工具呼叫（含被防呆攔截的呼叫）都會記錄以下 7 欄位，顯示於前端表格並可下載為 JSON：
`輪次`、`工具`、`參數`、`是否執行`、`結果摘要`、`RAG代號`、`官方網址數`。

---

## 3. 防呆與成本控制機制

| 項目 | 規則與上限 | 實作位置 |
| :--- | :--- | :--- |
| **預設離線模式** | API 開關預設關閉（0 次 API），提供模擬資料供介面測試 | `app.py` |
| **Session 請求上限** | 單一 session 最多 `30` 次 API 請求，超過即擋下 | `app.py` |
| **Agent 思考輪數上限** | 每題最多 `4` 輪（最後一輪僅輸出結構化答案，不再開放工具） | `agent.py` |
| **單工具呼叫上限** | `search_local_guide` 最多 2 次；`search_official_side_effects` 最多 2 次 | `agent.py` |
| **重複動作攔截** | 若模型提出與先前完全相同的工具名稱與參數，直接攔截不執行 | `agent.py` |
| **RAG 參數與門檻** | `query` 長度 1～50 字；`top_k=3`、`min_score=0.2`；整題共用代號 `r1, r2...` | `rag_helper.py` |
| **官方搜尋白名單** | `scope` 必須為「用藥安全」；網址僅保留 `fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw` | `med_search.py` / `agent.py` |
| **向量快取** | 同一個 session 內 `data/guide.txt` 僅計算一次 Embedding | `app.py` |

---

## 4. 本地衛教資料來源（`data/guide.txt`）

* **檔案路徑**：`data/guide.txt`（以空白行 `\n\n` 分段，共 13 段）
* **內容主題**：台灣官方宣導之用藥安全常識（含止痛藥與感冒藥五不原則：不過量、不併用、不長期、不刺激、不亂買等）。
* **參考來源**（請依實際貼入之網頁補齊）：
  * 衛生福利部食品藥物管理署（`https://www.fda.gov.tw/`）— 止痛藥與感冒藥五不原則等宣導文章
  * 衛生福利部（`https://www.mohw.gov.tw/`）— 用藥安全相關衛教資料

---

## 5. 驗收測試情境（紀錄存放於 `records/`）

| 編號 | 測試情境 | 測試問題 | 預期工具呼叫 | 預期狀態 | 紀錄檔 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | 僅本地 RAG | 止痛藥可以一次吃兩顆嗎？ | `search_local_guide` | `answered` | `records/01_rag_only.json` |
| 2 | 僅官方搜尋 | Acetaminophen 有什麼副作用與警語？ | `search_official_side_effects` | `answered` | `records/02_official_search_only.json` |
| 3 | 雙工具整合 | 忘記吃藥怎麼辦？另外 Acetaminophen 官方有什麼禁忌？ | 兩個工具皆呼叫 | `answered` | `records/03_dual_tool.json` |
| 4 | 無關問題攔截 | 明天台北會下雨嗎？ | 無（0 次工具呼叫） | `insufficient` | `records/04_irrelevant_blocked.json` |