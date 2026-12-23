import pandas as pd
from datetime import datetime, timedelta

class HotelPricingEngine:
    def __init__(self, data_dir: str = "data"):
        self.rooms_df = pd.read_csv(f"{data_dir}/room_rates.csv")
        self.halls_df = pd.read_csv(f"{data_dir}/banquet_halls.csv")
        self.catering_df = pd.read_csv(f"{data_dir}/catering_menu.csv")

    def _is_weekend(self, date_str: str) -> bool:
        """判斷是否為假日（週五=4, 週六=5）"""
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.weekday() in [4, 5]

    def calculate_quote(self, parsed_data: dict) -> dict:
        warnings = []
        line_items = []
        
        # 1. 計算住宿費用與 FOC 規則
        room_subtotal = 0
        if parsed_data.get("room_type_id") and parsed_data.get("room_count", 0) > 0:
            rm_id = parsed_data["room_type_id"]
            rm_count = parsed_data["room_count"]
            nights = max(1, parsed_data.get("nights", 1))
            
            room_info = self.rooms_df[self.rooms_df["room_type_id"] == rm_id].iloc[0]
            
            # 庫存檢查
            if rm_count > room_info["daily_quota"]:
                warnings.append(f"⚠️ 庫存警示：{room_info['room_type_name']} 每日上限 {room_info['daily_quota']} 間，客戶需求 {rm_count} 間已超額。")
            
            # 計算每晚房費（區分平假日）
            start_dt = datetime.strptime(parsed_data["check_in_date"], "%Y-%m-%d")
            foc_rooms = min(3, rm_count // 15)  # 每滿 15 間送 1 間，上限 3 間
            billable_rooms = rm_count - foc_rooms
            
            for n in range(nights):
                curr_date = (start_dt + timedelta(days=n)).strftime("%Y-%m-%d")
                is_wknd = self._is_weekend(curr_date)
                rate = room_info["weekend_rate"] if is_wknd else room_info["weekday_rate"]
                day_type = "假日" if is_wknd else "平日"
                
                nightly_cost = billable_rooms * rate
                room_subtotal += nightly_cost
                
                line_items.append({
                    "項目類別": "團體住宿",
                    "項目名稱": f"{room_info['room_type_name']} ({curr_date} {day_type})",
                    "單價": int(rate),
                    "計費數量": f"{billable_rooms} 間 (含 {foc_rooms} 間 FOC 免費房)" if foc_rooms > 0 else f"{billable_rooms} 間",
                    "小計(未稅)": int(nightly_cost)
                })

        # 2. 計算餐飲費用
        catering_subtotal = 0
        catering_service_fee = 0
        if parsed_data.get("catering_item_id") and parsed_data.get("catering_qty", 0) > 0:
            ct_id = parsed_data["catering_item_id"]
            ct_qty = parsed_data["catering_qty"]
            ct_info = self.catering_df[self.catering_df["item_id"] == ct_id].iloc[0]
            
            if ct_qty < ct_info["min_order_qty"]:
                warnings.append(f"⚠️ 餐飲起訂量提醒：{ct_info['item_name']} 最低起訂量為 {ct_info['min_order_qty']} {ct_info['unit']}。")
                
            catering_subtotal = ct_qty * ct_info["unit_price"]
            catering_service_fee = catering_subtotal * ct_info["service_charge_rate"]
            
            line_items.append({
                "項目類別": "宴會餐飲",
                "項目名稱": ct_info["item_name"],
                "單價": int(ct_info["unit_price"]),
                "計費數量": f"{ct_qty} {ct_info['unit']}",
                "小計(未稅)": int(catering_subtotal)
            })

        # 3. 挑選最適合的宴會廳與低消折抵判斷
        hall_rent = 0
        av_fee = 0
        hall_service_fee = 0
        selected_hall_name = "無需會議場地"
        
        if parsed_data.get("hall_seating_style"):
            style_col = f"cap_{parsed_data['hall_seating_style']}"
            guests = parsed_data.get("total_guests", 10)
            
            # 篩選容量足夠且面積最小的合適廳別（優化場地利用率）
            suitable_halls = self.halls_df[self.halls_df[style_col] >= guests].sort_values(by="area_ping")
            
            if suitable_halls.empty:
                warnings.append(f"⚠️ 場地容量警示：館內無單一廳別可容納 {guests} 人的 {parsed_data['hall_seating_style']} 排法，已暫配最大廳別。")
                hall_info = self.halls_df.sort_values(by="area_ping", ascending=False).iloc[0]
            else:
                hall_info = suitable_halls.iloc[0]
                
            selected_hall_name = hall_info["hall_name"]
            duration = parsed_data.get("hall_duration") or "full_day"
            raw_rent = hall_info["half_day_rent"] if duration == "half_day" else hall_info["full_day_rent"]
            duration_label = "半日" if duration == "half_day" else "全日"
            
            # 檢查餐飲未稅金額是否達標折抵場租
            if catering_subtotal >= hall_info["min_catering_spend"]:
                hall_rent = 0
                rent_note = f"{selected_hall_name} ({duration_label}場租 - 餐飲達低消全額折抵)"
            else:
                hall_rent = raw_rent
                rent_note = f"{selected_hall_name} ({duration_label}場租 - 未達餐飲低消 NT${int(hall_info['min_catering_spend']):,})"
                
            line_items.append({
                "項目類別": "場地租借",
                "項目名稱": rent_note,
                "單價": int(raw_rent),
                "計費數量": "1 場",
                "小計(未稅)": int(hall_rent)
            })
            
            if parsed_data.get("need_av_package"):
                av_fee = hall_info["av_package_fee"]
                line_items.append({
                    "項目類別": "設備加購",
                    "項目名稱": f"{selected_hall_name} 投影音響設備包套",
                    "單價": int(av_fee),
                    "計費數量": "1 組",
                    "小計(未稅)": int(av_fee)
                })
                
            hall_service_fee = (hall_rent + av_fee) * 0.10

        # 4. 彙總金額與預算檢核
        total_service_fee = catering_service_fee + hall_service_fee
        grand_total = room_subtotal + catering_subtotal + hall_rent + av_fee + total_service_fee
        
        budget = parsed_data.get("budget_limit")
        if budget and grand_total > budget:
            warnings.append(f"🚨 預算超支警示：報價總額 NT${int(grand_total):,} 已超出客戶預算上限 NT${int(budget):,}。")

        return {
            "client_name": parsed_data.get("client_name", "貴賓企業"),
            "selected_hall": selected_hall_name,
            "line_items": line_items,
            "room_subtotal": int(room_subtotal),
            "catering_subtotal": int(catering_subtotal),
            "hall_and_av_subtotal": int(hall_rent + av_fee),
            "total_service_fee": int(total_service_fee),
            "grand_total": int(grand_total),
            "deposit_required": int(grand_total * 0.30),
            "warnings": warnings
        }
