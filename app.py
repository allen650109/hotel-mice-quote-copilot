import streamlit as st
import pandas as pd
from utils.llm_parser import parse_client_inquiry
from utils.pricing_engine import HotelPricingEngine
from utils.doc_generator import generate_excel_quote, generate_beo_summary

st.set_page_config(page_title="飯店 MICE 業務智能報價工作台", page_icon="🏨", layout="wide")

st.title("🏨 飯店宴會廳與團體訂房｜智能報價工作台")
st.caption("Hybrid AI 架構：LLM 負責解析非結構化詢價單，Python 引擎執行精準庫存、FOC 與低消規則計價")

# 側邊欄：檢視飯店底層價目表（增加透明度與可信度）
with st.sidebar:
    st.header("📊 飯店底層資料庫檢視")
    engine = HotelPricingEngine(data_dir="data")
    
    with st.expander("🛏️ 團體房型價目表 (room_rates.csv)"):
        st.dataframe(engine.rooms_df, hide_index=True)
    with st.expander("🏛️ 宴會廳容量與低消 (banquet_halls.csv)"):
        st.dataframe(engine.halls_df, hide_index=True)
    with st.expander("🍽️ 餐飲與茶點價目 (catering_menu.csv)"):
        st.dataframe(engine.catering_df, hide_index=True)

# 主畫面分兩欄：左側輸入詢價，右側輸出報價
col1, col2 = st.columns([1, 1.3], gap="large")

with col1:
    st.subheader("1️⃣ 貼上客戶詢價內容")
    default_inquiry = (
        "你好，我們是創智科技福委會，預計 2026-11-14（週六）要辦一場 80 人的兩天一夜共識營。\n"
        "需要 40 間豪華雙床房，第一天下午需要一間可以容納 80 人的 U 型會議室（半天就好），"
        "並且需要投影音響設備。當天晚上我們要辦晚宴，預計訂 8 桌 16,800 元的桌菜。\n"
        "請問這樣總共多少錢？我們公司整體預算上限是 38 萬元。"
    )
    inquiry_input = st.text_area("客戶 Email / LINE 詢價文字：", value=default_inquiry, height=220)
    
    analyze_btn = st.button("🚀 執行 AI 解析與自動精準報價", type="primary", use_container_width=True)

with col2:
    st.subheader("2️⃣ 自動化核價結果與報表輸出")
    
    if analyze_btn:
        if not inquiry_input.strip():
            st.warning("請先輸入客戶詢價內容！")
        else:
            try:
                with st.spinner("🤖 步驟 1/2：Gemini 正在解析非結構化詢價需求..."):
                    parsed_data = parse_client_inquiry(inquiry_input)
                
                with st.spinner("⚙️ 步驟 2/2：Python 引擎正在核對庫存、FOC 規則與場租低消..."):
                    quote_result = engine.calculate_quote(parsed_data)
                
                # 顯示系統警示（如庫存不足、預算超支）
                for w in quote_result["warnings"]:
                    st.warning(w)
                
                # 核心指標卡片
                m1, m2, m3 = st.columns(3)
                m1.metric("報價總金額 (含服務費)", f"NT$ {quote_result['grand_total']:,}")
                m2.metric("應收訂金 (30%)", f"NT$ {quote_result['deposit_required']:,}")
                m3.metric("智能配屬場地", quote_result["selected_hall"])
                
                # 費用明細表
                st.markdown("#### 📋 報價明細表")
                df_display = pd.DataFrame(quote_result["line_items"])
                st.dataframe(df_display, use_container_width=True, hide_index=True)
                
                # 匯出功能區
                st.markdown("#### 📤 業務文件一鍵產出")
                dl_col1, dl_col2 = st.columns(2)
                
                excel_bytes = generate_excel_quote(quote_result, parsed_data)
                dl_col1.download_button(
                    label="📥 下載正式 Excel 報價單",
                    data=excel_bytes,
                    file_name=f"{quote_result['client_name']}_飯店專案報價單.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                
                with st.expander("查看 AI 解析出的結構化 JSON（給工程師除錯用）"):
                    st.json(parsed_data)
                    
                with st.expander("查看館內跨部門 BEO 活動通知單草稿"):
                    st.code(generate_beo_summary(quote_result, parsed_data), language="text")
                    
            except Exception as e:
                st.error(f"執行過程發生錯誤：{str(e)}")
    else:
        st.info("👈 點擊左側按鈕，系統將自動演示「週末房價 + 滿15送1 FOC + 餐飲未達低消計費 + 預算超支預警」的完整邏輯。")
