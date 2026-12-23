from pathlib import Path

from utils.doc_generator import generate_beo_summary, generate_excel_quote
from utils.pricing_engine import HotelPricingEngine

DATA_DIR = str(Path(__file__).resolve().parents[1] / "data")

DEFAULT_PARSED = {
    "client_name": "創智科技福委會",
    "check_in_date": "2026-11-14",  # 週六，假日房價
    "nights": 1,
    "total_guests": 80,
    "room_type_id": "RM02",
    "room_count": 40,
    "hall_seating_style": "u_shape",
    "hall_duration": "half_day",
    "need_av_package": True,
    "catering_item_id": "CT02",
    "catering_qty": 8,
    "budget_limit": 380000,
}


def test_default_demo_quote():
    engine = HotelPricingEngine(data_dir=DATA_DIR)
    result = engine.calculate_quote(DEFAULT_PARSED)

    # 40 間含 2 間 FOC，計費 38 間 × 假日房價 5,800
    assert result["room_subtotal"] == 38 * 5800
    # 8 桌 × 16,800，未達迎賓廳低消 160,000，場租照收
    assert result["catering_subtotal"] == 8 * 16800
    assert result["selected_hall"] == "迎賓廳"
    assert result["hall_and_av_subtotal"] == 32000 + 12000
    assert result["grand_total"] == 416640
    assert result["deposit_required"] == 124992
    assert any("預算超支" in w for w in result["warnings"])


def test_catering_reaching_minimum_waives_hall_rent():
    engine = HotelPricingEngine(data_dir=DATA_DIR)
    parsed = dict(DEFAULT_PARSED, catering_qty=10, budget_limit=None)
    result = engine.calculate_quote(parsed)

    # 10 桌 × 16,800 = 168,000 ≥ 低消 160,000，場租折抵，只剩設備費
    assert result["hall_and_av_subtotal"] == 12000
    assert result["warnings"] == []


def test_excel_and_beo_generation():
    engine = HotelPricingEngine(data_dir=DATA_DIR)
    result = engine.calculate_quote(DEFAULT_PARSED)

    excel_bytes = generate_excel_quote(result, DEFAULT_PARSED)
    assert excel_bytes[:2] == b"PK"  # xlsx 為 zip 格式

    beo = generate_beo_summary(result, DEFAULT_PARSED)
    assert "創智科技福委會" in beo
    assert "迎賓廳" in beo
