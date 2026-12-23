import io
import pandas as pd
from datetime import datetime

def generate_excel_quote(quote_result: dict, parsed_data: dict) -> bytes:
    """產出可供下載的 Excel 正式報價單"""
    output = io.BytesIO()
    
    df_items = pd.DataFrame(quote_result["line_items"])
    
    # 建立彙總表
    summary_data = [
        {"項目": "客戶名稱", "內容": quote_result["client_name"]},
        {"項目": "入住/活動日期", "內容": parsed_data.get("check_in_date", "")},
        {"項目": "預計人數", "內容": f"{parsed_data.get('total_guests', 0)} 人"},
        {"項目": "配屬宴會廳", "內容": quote_result["selected_hall"]},
        {"項目": "住宿費用小計 (免服務費)", "內容": f"NT$ {quote_result['room_subtotal']:,}"},
        {"項目": "餐飲費用小計 (未稅)", "內容": f"NT$ {quote_result['catering_subtotal']:,}"},
        {"項目": "場地與設備小計 (未稅)", "內容": f"NT$ {quote_result['hall_and_av_subtotal']:,}"},
        {"項目": "10% 服務費 (餐飲與場地)", "內容": f"NT$ {quote_result['total_service_fee']:,}"},
        {"項目": "專案報價總金額 (含服務費，未稅)", "內容": f"NT$ {quote_result['grand_total']:,}"},
        {"項目": "應付訂金 (30%)", "內容": f"NT$ {quote_result['deposit_required']:,}"},
        {"項目": "報價單產出時間", "內容": datetime.now().strftime("%Y-%m-%d %H:%M")}
    ]
    df_summary = pd.DataFrame(summary_data)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_summary.to_excel(writer, sheet_name="報價總表", index=False)
        df_items.to_excel(writer, sheet_name="費用明細表", index=False)
        
    return output.getvalue()

def generate_beo_summary(quote_result: dict, parsed_data: dict) -> str:
    """產出館內跨部門（房務/廚務/宴會部）溝通用的 BEO 摘要"""
    beo_text = f"""
【內部宴會活動通知單 (BEO) 草稿】
-----------------------------------------
■ 團體名稱：{quote_result['client_name']}
■ 活動日期：{parsed_data.get('check_in_date')} (共 {parsed_data.get('nights', 1)} 晚)
■ 總人數：{parsed_data.get('total_guests')} 人
■ 房務部備註：需求房型 {parsed_data.get('room_type_id') or '無'}，共 {parsed_data.get('room_count', 0)} 間。
■ 宴會部備註：配屬【{quote_result['selected_hall']}】，桌型排法：{parsed_data.get('hall_seating_style') or '無'}，投影音響需求：{'是' if parsed_data.get('need_av_package') else '否'}。
■ 餐飲部備註：餐飲代碼 {parsed_data.get('catering_item_id') or '無'}，數量：{parsed_data.get('catering_qty', 0)}。
-----------------------------------------
※ 業務預估總營收：NT$ {quote_result['grand_total']:,}（應收訂金：NT$ {quote_result['deposit_required']:,}）
    """
    return beo_text.strip()
