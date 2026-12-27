# SPEC｜智慧藥袋翻譯與用藥小幫手（Vision＋Agent＋RAG＋官方搜尋）

組別名稱：（請填寫組別與人數）｜核可日期：第14週課堂｜老師核可：⬜（待核可）

> 這份規格在寫程式**之前**完成，寫程式時連同第8節一起交給AI。實作中改了什麼，記在第9節。

## 1 一句話說明

讓**一般民眾與長輩家屬**上傳藥袋照片或輸入用藥疑問時，助理能先**以白話文辨識藥袋資訊**，再透過 Agent **自己決定要查本地用藥衛教指南（RAG）還是台灣官方網站（Function Calling）**，所有回答都附可核對的來源與防呆警告。

## 2 核心流程

路線：**Agent＋RAG＋Function Calling（官方 `web_search`）＋ Vision 辨識**
（起點：藥袋 Vision 辨識 App ＋ 第11週修訂版 App 的 RAG 檢索函式 ＋ 第13週官方搜尋模組 ＋ 第14週 Agent 迴圈）

[階段一：藥袋辨識]
使用者上傳藥袋照片 → gpt-4o-mini Vision 辨識 → JSON Schema 輸出 5 個欄位（藥品卡片）

[階段二：雙工具 Agent 查詢]
使用者點擊「查詢此藥」或輸入用藥問題 → ①問模型下一步
  ├─ 模型提出 search_local_guide(query) → ②檢查參數與上限 → ③本地 RAG 檢索：問題向量 × 衛教文件向量 → 前3段，登記成 r1、r2…
  ├─ 模型提出 search_official_side_effects(drug_name, scope) → ②build_med_search_task 檢查 → ③呼叫 web_search（限定 fda.gov.tw、mohw.gov.tw、nhi.gov.tw）→ read_search_result 核對網域
  └─ 模型不再用工具 → 最後答案（status、answer、source_ids、official_urls）→ 檢查只引用查到的代號與白名單網址
④ 工具結果交回模型，回到①；最多 4 輪，最後一輪只能回答
被擋下（次數上限、重複動作、範圍外）：不執行，之後只能用已有資料回答或回 insufficient

### 2-1 介面

AI要照這裡寫，不可以自己改格式；要改，先改這裡並記在第9節。

**資料**：
* `data/*.txt`：組員整理的通用用藥衛教文件（如：服藥時間定義、忘記吃藥怎麼辦、常見飲食交互作用如葡萄柚與酒精、藥品保存），空白行分段，來源標成檔名。
* `questions.json`：驗收題，每題有 `情境`、`question`、`預期行為`。

**工具**（模型提出後，程式先檢查參數才執行；不合格就停止、不執行）

| 工具 | 參數與限制 | 交回模型的結果 | 每題上限 |
|---|---|---|---|
| `search_local_guide` | `query`：字串，1～50字 | `{"results": [{"source_id", "source", "text", "score"}]}`：前3段、相似度門檻0.2；代號 `r1`、`r2`… 整題共用 | 2次 |
| `search_official_side_effects` | `drug_name`：1～50字（非空白、非網址、非「無法辨識」）；`scope`：必須為「用藥安全」 | `{"answer", "sources": [官方網址], "search_queries": [實際搜尋字詞]}`；經 `read_search_result` 確認所有網址皆在白名單內 | 2次 |

每題最多 4 輪，最後一輪只能回答。工具和參數與之前完全相同算重複動作，要擋下。

**藥袋辨識輸出**（Structured Outputs / `MEDICATION_SCHEMA`）：
陣列中包含 `drug_name`（藥名）、`purpose`（主要用途）、`usage`（服用方式）、`side_effects`（常見副作用）、`precautions`（注意事項）。模糊無法辨識時必須填「無法辨識，請洽詢藥師」。

**Agent 最後答案**（Structured Outputs）：
`{"status": "answered"或"insufficient", "answer": 文字, "source_ids": [代號], "official_urls": [網址]}`。
`answered` 至少要有 1 個 `source_ids` 或 `official_urls`；只能引用這題真的查到的代號與官方網址。

**畫面**（由上到下）

1. 頂部 API 開關（預設關閉，0 次 API）與離線規格檢查練習區。
2. 藥袋圖片上傳區與「開始判讀藥袋資訊」按鈕（輸出藥品卡片）。
3. 藥品卡片下方查詢按鈕 / 用藥問題輸入框。
4. Agent 回答與結束原因；**只有 `answered` 才列出 RAG 原文段落（可展開）與官方來源網址連結**。
5. 每一步的執行紀錄表格（7欄位）：輪次、工具、參數、結果（代號/網址或被擋下原因）。
6. 這個 session 已送出的請求數／30。
7. 下載本題紀錄（JSON，不含金鑰）。

**設定**：`OPENAI_API_KEY`、`OPENAI_MODEL`（預設 `gpt-4o-mini`）、`OPENAI_EMBEDDING_MODEL`（預設 `text-embedding-3-small`）。本機寫在 `.env`，雲端寫在 Secrets。

## 3 必做與不做

| 必做（最多3項） | 不做（這次範圍外） |
|---|---|
| ① 藥袋照片 Vision 辨識，輸出固定 5 欄位 JSON 卡片 | 醫療診斷、自行調整劑量或開立處方建議 |
| ② 雙工具 Agent 迴圈：本地衛教 RAG（`search_local_guide`）＋官方網站搜尋（`search_official_side_effects`） | 建立全台灣所有藥品的完整仿單資料庫、使用者登入與歷史病例紀錄 |
| ③ 部署到 Streamlit Community Cloud，具成本開關、請求上限與防呆攔截 | 語音朗讀、LINE Bot 串接、多 Agent 協作 |

## 4 資料來源與可公開範圍

- `data/` 衛教文件：整理自衛福部與食藥署公開之通用用藥安全宣導資料，可公開。
- 官方搜尋來源：嚴格限定 `fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw` 三個台灣政府醫藥網域。
- 測試用藥袋照片：去識別化（遮蔽真實姓名、病歷號與身分證字號）之範例藥袋。

## 5 分工

| 組員 | 負責 | 檔案或區塊 |
|---|---|---|
| A | 主程式介面、API 開關、Vision 辨識與狀態管理 | `app.py` |
| B | 官方網站搜尋與防呆檢查（Function Calling） | `med_search.py` |
| C | 本地衛教資料、RAG 檢索工具、Agent 迴圈與驗收部署 | `data/`、`rag_helper.py`、`agent.py`、`期末驗收表.md` |

*(請依實際組員人數調整認領表，報告時每人講解自己負責模組的輸入、輸出與呼叫的 API。)*

## 6 驗收情境

問題放在 `questions.json`。以實際執行結果為準。

| # | 情境 | 輸入 | 怎麼算通過 |
|---|---|---|---|
| 1 | 離線防呆 | 離線區 `scope` 選「不在範圍」或藥名留白／填「無法辨識」 | 0 次 API 直接攔截並顯示錯誤訊息 |
| 2 | 藥袋辨識 | 上傳清晰範例藥袋照片（開啟 API） | 正確辨識出藥品卡片與 5 個固定欄位 |
| 3 | RAG 一般 | 藥袋上的藥忘記吃怎麼辦？ | 呼叫 `search_local_guide`，引用 `data/` 原文段落代號 |
| 4 | 官方搜尋 | 查詢 `Acetaminophen` 官方副作用與來源 | 呼叫 `search_official_side_effects`，附上台灣官方網域連結 |
| 5 | 多步驟 | 這個藥可以配葡萄柚汁嗎？官方有什麼警語？ | Agent 分別呼叫 RAG 與官方搜尋，整合兩邊來源回答 |
| 6 | 範圍外 | 明天台北會下雨嗎？ / 幫我推薦股票 | 不用工具，直接回 `insufficient` |
| 7 | 雲端 | 用雲端網址、沒登入組員帳號的視窗跑情境 1 與 4 | 雲端結果與本機一致，且預設不耗 API |
| 8 | 擋下與失敗 | 拿掉金鑰；或照片模糊／搜尋未完成 | 顯示看得懂的錯誤訊息，不把一般回答當作官方搜尋結果 |

## 7 成本上限

- 辨識一張藥袋：1 次 Vision API。
- 每題 Agent 查詢：最多 2 次 Embedding ＋ 2 次 `web_search` ＋ 4 次模型決策。
- 每個 session 最多 30 次請求，超過就擋下。
- 報告結束後移除 Streamlit Community Cloud 上的金鑰。

## 8 給AI的規則

1. 只用 Streamlit 加 OpenAI Python SDK，不換框架、不加新套件；用到的套件都要寫進 `requirements.txt`。
2. 專案拆成 4 個 `.py` 模組：`app.py`、`med_search.py`、`rag_helper.py`、`agent.py`。
3. 金鑰用 `read_setting` 讀，**不可寫在程式裡**；`.env` 與 `.streamlit/secrets.toml` 要在 `.gitignore`。
4. OpenAI client 設定 `max_retries=0`、`timeout=60`；Responses 設定 `store=False`。
5. 模型提出的工具與參數，**一律先檢查才執行**；`web_search` 必經 `build_med_search_task` 與 `read_search_result` 驗證。
6. 迴圈要有上限（輪數、各工具次數），重複動作要擋下；擋下後只能回答。
7. 最後答案只能引用這題真的查到的段落代號或白名單官方網址。
8. 按按鈕才呼叫 API；結果存在 `st.session_state`，畫面重跑不可重送請求。雲端相容：不用絕對路徑、不靠寫檔保存資料。
9. 不做第3節「不做」欄的功能；每次改完，說明改了哪些檔案以及怎麼測。
10. 給模型的規則（instructions）至少要有：只依查到的段落與官方搜尋結果回答，查不到就回 `insufficient`，不可自行編造醫療建議；若為模糊照片或無關問題直接擋下或回 `insufficient`；固定提醒「本系統僅供衛教參考，實際用藥請遵照醫師與藥師指示」。
11. 出錯時：API 失敗不自動重試，畫面顯示看得懂的錯誤；沒有完成 `web_search` 不可將一般回答當成官方搜尋成果。

## 9 修改紀錄

| 日期 | 改了什麼 | 為什麼 |
|---|---|---|
| 規劃初期 | 從純 `web_search` 升級為「本地 RAG ＋ 官方 `web_search` ＋ Agent 迴圈」4 檔案架構 | 兼顧通用衛教的原文核對（RAG）與特定藥名副作用查核（Function Calling） |