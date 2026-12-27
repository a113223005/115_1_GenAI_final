# 💊 智慧藥袋翻譯與用藥小幫手

結合 **Vision 藥袋辨識**、**本地衛教 RAG 檢索**、**台灣官方網站搜尋** 與 **雙工具 Agent 決策迴圈** 的 Streamlit 應用程式。

> ⚠️ **免責聲明**：本系統僅供資訊整理與衛教參考，不能取代醫師或藥師之專業診斷。若服藥後出現嚴重不適，請立即就醫。

---

## ✨ 功能特色

1. **離線搜尋規格測試（0 次 API）**：在不消耗額度的情況下，測試 `med_search.py` 的參數檢查與官方網域限制。
2. **藥袋照片辨識（Vision + Structured Outputs）**：上傳藥袋照片，自動萃取藥名、用途、服用方式、副作用與注意事項，並提供一鍵查詢台灣官方副作用。
3. **雙工具 Agent 用藥問答**：
   * 自動調度 **本地衛教 RAG**（`data/guide.txt`）與 **台灣官方搜尋**（`fda.gov.tw`、`mohw.gov.tw`、`nhi.gov.tw`）。
   * 內建防呆守門員（輪數上限、次數上限、重複動作攔截、引用來源核對）。
   * 完整呈現 7 欄位執行紀錄表格，並支援一鍵下載本題 `JSON` 紀錄。
4. **成本控制**：預設關閉真實 API（離線模擬模式），並限制單一 session 最多 `30` 次 API 請求，本地衛教向量支援快取不重複計算。

---

## 📁 專案結構

```text
.
├── app.py              # Streamlit 主程式（UI、藥袋辨識、API 開關與成本控制）
├── agent.py            # 雙工具 Agent 迴圈、防呆守門員、答案驗證與步驟紀錄
├── rag_helper.py       # 本地衛教文件讀取、切段、向量相似度檢索工具
├── med_search.py       # 台灣官方網站搜尋工具與參數檢查
├── SPEC.md             # 系統規格書與驗收標準
├── README.md           # 專案說明文件
├── data/
│   └── guide.txt       # 本地通用用藥衛教文件（以空白行分段）
└── records/            # 4 題驗收測試下載的 JSON 紀錄檔
```

---

## 🚀 本機啟動方式

### 1. 安裝套件
```bash
pip install streamlit openai python-dotenv
```

### 2. 設定環境變數
在專案根目錄建立 `.env` 檔案（請勿將 `.env` 上傳至 GitHub）：
```env
OPENAI_API_KEY=你的_OpenAI_API_Key
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

### 3. 啟動應用程式
```bash
python -m streamlit run app.py
```

打開瀏覽器（預設 `http://localhost:8501`）：
* **未勾選**「啟用真實 API」：離線模擬模式（0 次 API），可測試畫面與防呆流程。
* **勾選**「啟用真實 API」：啟用真實 Vision 辨識、RAG 向量檢索、官方網站搜尋與雙工具 Agent。

---

## 🛠️ 技術棧

* **介面**：Streamlit
* **AI 模型**：OpenAI API（`gpt-4o-mini` / `text-embedding-3-small`）
* **架構**：Agent（Function Calling + Structured Outputs）+ RAG + Vision + Web Search