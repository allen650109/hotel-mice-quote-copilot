import os
import json
from typing import Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

class InquirySchema(BaseModel):
    client_name: str = Field(description="客戶公司或團體名稱，若未提及則填 '貴賓企業'")
    check_in_date: str = Field(description="入住或活動開始日期，格式為 YYYY-MM-DD")
    nights: int = Field(description="住宿晚數，若無住宿則為 0", default=1)
    total_guests: int = Field(description="預計總人數")
    room_type_id: Optional[str] = Field(description="對應房型代碼: RM01(精緻雙人房), RM02(豪華雙床房), RM03(行政三人房), RM04(尊榮家庭房), RM05(主管套房)。若無住宿需求填 None")
    room_count: int = Field(description="需要的客房總間數", default=0)
    hall_seating_style: Optional[str] = Field(description="會議室排法需求: 'theater'(劇院), 'classroom'(課堂), 'u_shape'(U型), 'banquet'(宴會桌), 若無會議需求填 None")
    hall_duration: Optional[str] = Field(description="會議室租用時段: 'half_day'(半日) 或 'full_day'(全日)，若無填 None")
    need_av_package: bool = Field(description="是否需要投影音響設備包套", default=False)
    catering_item_id: Optional[str] = Field(description="餐飲代碼: CT01(12800桌菜), CT02(16800桌菜), CT03(20800桌菜), CT04(1180自助餐), CT05(350半日茶點), CT06(650全日茶點)。若無填 None")
    catering_qty: int = Field(description="餐飲數量（桌數或人數）", default=0)
    budget_limit: Optional[int] = Field(description="客戶提及的總預算上限（新台幣），若未提及則填 None")

def parse_client_inquiry(inquiry_text: str) -> dict:
    """使用 Gemini API 將非結構化詢價文字轉換為結構化字典"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("找不到 GEMINI_API_KEY，請確認 .env 檔案設定。")

    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    你是一位專業的飯店 MICE（會展與團體業務）助理。
    請從以下客戶的詢價內容中，精準萃取出結構化訂房與宴會需求。
    若客戶未明確指定房型，雙人房預設對應 RM02（豪華雙床房）；若未指定桌菜等級，預設對應 CT01（經典商務迎賓宴）。
    若日期未寫年份，請預設為 2026 年。

    客戶詢價內容：
    {inquiry_text}
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=InquirySchema,
            temperature=0.1,
        ),
    )
    
    return json.loads(response.text)
