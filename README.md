# 飯店 MICE 業務智能報價工作台（模擬專案）

Hybrid AI 架構的個人模擬專案：LLM 只負責把非結構化詢價文字解析成結構化需求，實際金額一律由 Python 規則引擎依價目表計算，避免模型直接算錢造成錯誤。

> 本專案的房價、場租、餐飲價格與低消皆為模擬資料，不代表任何真實飯店報價，也非企業導入實績。

## 架構

```mermaid
flowchart LR
    A[客戶詢價文字] --> B[Gemini 結構化解析<br/>Pydantic Schema 驗證]
    B --> C[Python 計價引擎]
    D[(模擬價目表 CSV<br/>房型 / 宴會廳 / 餐飲)] --> C
    C --> E[報價明細與警示]
    C --> F[Excel 正式報價單]
    C --> G[館內 BEO 通知單草稿]
```

## 功能

- Gemini 解析客戶名稱、日期、人數、房型、會議排法、餐飲與預算，輸出經 Pydantic Schema 約束的 JSON
- 住宿計價：平日／假日（週五、週六）房價、每日庫存警示、每滿 15 間送 1 間 FOC（上限 3 間）
- 宴會廳配屬：依排法容量挑選面積最小的合適廳別；餐飲未稅金額達低消時場租全額折抵
- 餐飲計價：起訂量提醒、10% 服務費
- 預算超支警示、30% 訂金計算
- 一鍵產出 Excel 報價單（報價總表＋費用明細表）與跨部門 BEO 摘要
- Streamlit 介面，側邊欄可檢視底層模擬價目表

## 執行方式

```bash
python -m pip install -r requirements.txt
```

在專案根目錄建立 `.env`（可參考 `.env.example`）並填入自己的 Gemini API Key：

```text
GEMINI_API_KEY=你的金鑰
```

啟動：

```bash
streamlit run app.py
```

## 測試

計價引擎與文件產出不需 API Key 即可測試：

```bash
python -m pytest tests -q
```

## 專案結構

```text
app.py                  Streamlit 介面
utils/llm_parser.py     Gemini 結構化解析（Pydantic Schema）
utils/pricing_engine.py 規則計價引擎（庫存、FOC、低消、預算檢核）
utils/doc_generator.py  Excel 報價單與 BEO 產出
data/                   模擬價目表（房型、宴會廳、餐飲）
tests/                  計價與文件產出測試
```

## 已知邊界

- 價目與規則為模擬情境，未串接真實訂房／宴會系統，庫存僅為每日上限檢查，不含實際房況占用
- 總金額為未稅小計加服務費，未另計營業稅
- LLM 解析結果仍應由業務人員確認後再寄出正式報價

## 作者

宋璨宇（Son）— 弘光科技大學老人福利與長期照顧事業系畢業，結合長照現場理解與 AI 應用開發，目標為桃園地區前端、後端與 AI 應用工程師職務。

GitHub：[allen650109](https://github.com/allen650109)
