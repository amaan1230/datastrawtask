from typing import Optional, List
from datetime import date
import json, os, uuid
from pathlib import Path

# ── Brand Knowledge Base ──────────────────────────────────────────────────────

BRANDS = [
    {
        "id": "glow_organics",
        "name": "Glow Organics",
        "description": "Premium organic skincare brand focusing on natural beauty products.",
        "policies": [
            {
                "id": "go_return", "type": "return", "title": "Return Policy",
                "content": "Returns must be initiated within 14 days of receiving your delivery. Items must be completely unopened, unused, and in their original sealed packaging. The customer is responsible for return shipping costs."
            },
            {
                "id": "go_refund", "type": "refund", "title": "Refund Policy",
                "content": "Refunds are processed back to the original payment method after inspection (3-5 business days). For items that arrived damaged, customers are eligible for a full refund or free replacement without returning the item, provided they send photo proof within 48 hours of delivery."
            },
            {
                "id": "go_shipping", "type": "shipping", "title": "Shipping Policy",
                "content": "Standard shipping within India takes 3-5 business days. Express shipping takes 1-2 business days. Free shipping on orders above ₹1,500; flat ₹99 below."
            },
            {
                "id": "go_cancellation", "type": "cancellation", "title": "Cancellation Policy",
                "content": "Orders can only be cancelled within 1 hour of placing them. Once sent to our packaging facility we can no longer process cancellations."
            },
        ],
    },
    {
        "id": "hydroflask_india",
        "name": "HydroFlask India",
        "description": "Eco-friendly insulated stainless steel water bottles and flasks.",
        "policies": [
            {
                "id": "hf_return", "type": "return", "title": "Return Policy",
                "content": "30-day return policy for unused flasks in original condition and packaging. Return shipping is free — we provide a pre-paid label on request."
            },
            {
                "id": "hf_refund", "type": "refund", "title": "Refund Policy",
                "content": "Refunds processed within 7-10 business days after warehouse receipt. Broken or damaged flasks get a free replacement if reported with photos within 7 days of delivery. No return needed for damaged items."
            },
            {
                "id": "hf_shipping", "type": "shipping", "title": "Shipping Policy",
                "content": "Free standard shipping nationwide on all orders, delivered in 5-7 business days. Express shipping is not currently offered."
            },
            {
                "id": "hf_cancellation", "type": "cancellation", "title": "Cancellation Policy",
                "content": "Cancellations or modifications are permitted up to 12 hours after placing the order, or until the tracking number is generated."
            },
        ],
    },
    {
        "id": "purebrew_coffee",
        "name": "PureBrew Coffee",
        "description": "Gourmet freshly roasted coffee beans and brewing equipment.",
        "policies": [
            {
                "id": "pb_return", "type": "return", "title": "Return Policy",
                "content": "We do not accept returns on coffee beans (perishable). Brewing equipment can be returned within 10 days of delivery if unused, clean, and in original packaging."
            },
            {
                "id": "pb_refund", "type": "refund", "title": "Refund Policy",
                "content": "Equipment refunds processed within 5 business days of return. Torn or damaged coffee bags get a fresh replacement for free if reported with a photo within 3 days of delivery. Equipment damaged in transit is replaced for free."
            },
            {
                "id": "pb_shipping", "type": "shipping", "title": "Shipping Policy",
                "content": "Standard shipping 2-4 business days. Coffee roasted to order ships within 24h. Free shipping on orders over ₹999; flat ₹75 below."
            },
            {
                "id": "pb_cancellation", "type": "cancellation", "title": "Cancellation Policy",
                "content": "Cancellations are only accepted within 30 minutes of order placement due to same-day roasting."
            },
        ],
    },
]

KEYWORD_MAP = {
    "return":       ["return", "exchange", "send back", "policy"],
    "refund":       ["refund", "money", "broken", "damaged", "dent", "faulty",
                     "replacement", "replace", "shattered", "cracked", "leak",
                     "torn", "stale", "photo"],
    "shipping":     ["ship", "delivery", "arrive", "days", "tracking", "charge",
                     "postage", "courier", "express"],
    "cancellation": ["cancel", "stop", "modify", "change order"],
}


def get_brand(brand_id: str) -> Optional[dict]:
    return next((b for b in BRANDS if b["id"] == brand_id), None)


def search_policies(brand_id: str, query: str) -> List[dict]:
    brand = get_brand(brand_id)
    if not brand:
        return []
    q = query.lower()
    matches = [
        p for p in brand["policies"]
        if any(kw in q for kw in KEYWORD_MAP.get(p["type"], []))
    ]
    if not matches:
        # fallback: return return + refund policies
        matches = [p for p in brand["policies"] if p["type"] in ("return", "refund")]
    return matches


# ── Flat-file JSON Database ───────────────────────────────────────────────────

DB_PATH = Path(__file__).parent.parent / "src" / "data" / "logs.json"


def _read_logs() -> List[dict]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not DB_PATH.exists():
        DB_PATH.write_text("[]")
    return json.loads(DB_PATH.read_text(encoding="utf-8"))


def _write_logs(logs: List[dict]) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    DB_PATH.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")


def db_all_logs() -> List[dict]:
    return _read_logs()


def db_add_log(entry: dict) -> dict:
    logs = _read_logs()
    new = {
        **entry,
        "id": f"log_{uuid.uuid4().hex[:12]}",
        "timestamp": date.today().isoformat(),
        "status": "pending",
    }
    logs.insert(0, new)
    _write_logs(logs)
    return new


def db_update_log(log_id: str, updates: dict) -> Optional[dict]:
    logs = _read_logs()
    for i, log in enumerate(logs):
        if log["id"] == log_id:
            logs[i] = {**log, **updates}
            _write_logs(logs)
            return logs[i]
    return None


# ── Date Arithmetic Helper ────────────────────────────────────────────────────

def days_between(date_str: str) -> Optional[int]:
    try:
        d = date.fromisoformat(date_str)
        return (date.today() - d).days
    except Exception:
        return None
