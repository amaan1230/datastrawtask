"""
LLM Orchestrator
-----------------
Handles all AI model calls. Supports:
  1. Google Gemini API  (if GEMINI_API_KEY is set)
  2. Heuristic fallback engine  (works with zero API keys)

Receives the fully-assembled system prompt from main.py and returns the
generated reply string. All guardrail instructions are already baked
into the prompt before this module is called.
"""

import os
import httpx
from typing import Optional
from backend.core import get_brand, days_between


GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta"
    "/models/gemini-1.5-flash:generateContent"
)


async def generate(system_prompt: str, api_key: Optional[str] = None) -> str:
    """
    Try Gemini first; fall back to heuristic engine on any failure
    or if no API key is provided.
    """
    key = api_key or os.getenv("GEMINI_API_KEY", "")
    if key:
        try:
            return await _call_gemini(system_prompt, key)
        except Exception as e:
            print(f"[Orchestrator] Gemini call failed ({e}), using heuristic fallback.")

    return _heuristic_fallback(system_prompt)


# ── Gemini API ────────────────────────────────────────────────────────────────

async def _call_gemini(system_prompt: str, api_key: str) -> str:
    payload = {
        "contents": [{"parts": [{"text": system_prompt}]}],
        "generationConfig": {"temperature": 0.15, "maxOutputTokens": 350},
    }
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            f"{GEMINI_URL}?key={api_key}",
            json=payload,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key
            },
        )
        resp.raise_for_status()
        data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


# ── Heuristic Fallback Engine ─────────────────────────────────────────────────
# Parses the system prompt to re-derive context, then returns a realistic reply.

def _heuristic_fallback(system_prompt: str) -> str:
    """
    A rule-based reply generator that produces realistic, policy-compliant
    responses without requiring any external API. Useful for demos and CI.
    """
    p = system_prompt.lower()

    # Extract customer name from prompt
    customer_name = "there"
    for line in system_prompt.splitlines():
        if "customer name:" in line.lower():
            customer_name = line.split(":", 1)[-1].strip()
            break

    guardrail_triggered = "guardrail warning" in p

    # ── Glow Organics ─────────────────────────────────────────────────────────
    if "glow organics" in p:
        if guardrail_triggered:
            return (
                f"Hi {customer_name},\n\n"
                "Thank you for reaching out to Glow Organics. I completely understand your frustration and "
                "I'm sorry to hear about the issue with your order.\n\n"
                "Unfortunately, our policy requires that any damaged or broken items be reported within 48 hours "
                "of delivery for a refund or free replacement. As this window has passed, we are unable to "
                "process a standard claim.\n\n"
                "I have escalated your case to our senior support team for a special review, and they will reach "
                "out to you within 24 hours. In the meantime, please accept a 10% discount code — "
                "**GLOW10** — as a gesture of goodwill on your next purchase.\n\n"
                "Warm regards,\nGlow Organics Customer Support"
            )
        if any(w in p for w in ["broken", "damaged"]):
            return (
                f"Hi {customer_name},\n\n"
                "Thank you for contacting Glow Organics. I'm truly sorry your order arrived with a broken bottle!\n\n"
                "Great news — since it was reported promptly, we will arrange a full refund or a free replacement "
                "immediately. Please reply with a clear photo of the damaged bottle, and we'll get this sorted "
                "right away. You do not need to return the broken item.\n\n"
                "Warm regards,\nGlow Organics Customer Support"
            )
        return (
            f"Hi {customer_name},\n\n"
            "Thank you for reaching out to Glow Organics! We're happy to help.\n\n"
            "For returns, unopened items can be sent back within 14 days of delivery, and we'll process "
            "your refund within 3-5 business days. Let us know how we can assist further!\n\n"
            "Best regards,\nGlow Organics Customer Support"
        )

    # ── HydroFlask India ──────────────────────────────────────────────────────
    if "hydroflask" in p:
        if guardrail_triggered:
            return (
                f"Hi {customer_name},\n\n"
                "Thank you for contacting HydroFlask India. I'm sorry to hear about the issue with your flask.\n\n"
                "Our policy allows free replacements for damaged flasks when reported within 7 days of delivery. "
                "Unfortunately, as this window has passed, we are unable to process a standard replacement.\n\n"
                "I would be happy to escalate this to my supervisor to see if a special exception can be made. "
                "I'll follow up with you as soon as I have an update.\n\n"
                "Warm regards,\nHydroFlask Customer Support"
            )
        if any(w in p for w in ["broken", "damaged", "dent", "cracked"]):
            return (
                f"Hi {customer_name},\n\n"
                "Thank you for contacting HydroFlask India. I'm so sorry your flask arrived damaged!\n\n"
                "We will send you a brand-new replacement flask completely free of charge. Please reply with "
                "a photo of the damage and we'll dispatch the replacement immediately — no need to return "
                "the damaged item.\n\n"
                "Warm regards,\nHydroFlask Customer Support"
            )
        return (
            f"Hi {customer_name},\n\n"
            "Thank you for reaching out to HydroFlask India! We offer free nationwide shipping and a "
            "30-day return policy for unused flasks in original packaging.\n\n"
            "Let us know how we can help!\n\nBest regards,\nHydroFlask Customer Support"
        )

    # ── PureBrew Coffee ───────────────────────────────────────────────────────
    if guardrail_triggered:
        if "beans" in p or "coffee" in p or "bag" in p:
            return (
                f"Hi {customer_name},\n\n"
                "Thank you for contacting PureBrew Coffee. I'm sorry to hear about the issue with your order.\n\n"
                "Unfortunately, our policy requires that damaged or stale coffee bags be reported within "
                "3 days of delivery, and we are unable to issue a replacement after this window. Additionally, "
                "coffee beans are non-returnable due to their perishable nature.\n\n"
                "As a token of appreciation for your loyalty, please use code **PUREBREW10** for 10% off "
                "your next order. We hope to brew a better experience for you next time!\n\n"
                "Best regards,\nPureBrew Customer Support"
            )
        return (
            f"Hi {customer_name},\n\n"
            "Thank you for contacting PureBrew Coffee. I'm sorry about the inconvenience.\n\n"
            "Our brewing equipment return window is 10 days from delivery for unused items in original packaging. "
            "As this period has passed, we cannot process a standard return, but I'd love to help you "
            "troubleshoot any issues you may be experiencing.\n\n"
            "Warm regards,\nPureBrew Customer Support"
        )
    if any(w in p for w in ["torn", "damaged", "broken"]):
        return (
            f"Hi {customer_name},\n\n"
            "Thank you for contacting PureBrew Coffee. I'm sorry your order didn't arrive in perfect condition!\n\n"
            "We'll roast and ship a fresh replacement bag to you right away, completely free. Please send a "
            "quick photo of the damaged bag and we'll get this processed immediately.\n\n"
            "Best regards,\nPureBrew Customer Support"
        )
    return (
        f"Hi {customer_name},\n\n"
        "Thank you for reaching out to PureBrew Coffee! We'd be happy to help.\n\n"
        "Please note that brewing equipment can be returned within 10 days if unused, while fresh "
        "coffee beans are non-returnable due to their perishable nature.\n\n"
        "Best regards,\nPureBrew Customer Support"
    )
