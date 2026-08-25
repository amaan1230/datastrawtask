"""
AI Guardrails Engine
---------------------
All deterministic policy-compliance checks run HERE, before the LLM is ever called.
The engine returns a structured GuardrailResult that the LLM orchestrator uses to
constrain the model's response.
"""

from dataclasses import dataclass
from typing import Optional
from backend.core import days_between


@dataclass
class GuardrailResult:
    triggered: bool
    reason: str          # Human-readable explanation shown in the UI
    instruction: str     # Injected into the LLM system prompt to constrain output


def evaluate(
    brand_id: str,
    customer_message: str,
    delivery_date: Optional[str],
) -> GuardrailResult:
    """
    Run deterministic policy checks against the customer's message.
    Returns a GuardrailResult indicating whether a violation was detected,
    and what instruction to inject into the LLM prompt.
    """
    q = customer_message.lower()
    days = days_between(delivery_date) if delivery_date else None

    is_damage_query  = any(w in q for w in ["broken", "damaged", "dent", "cracked", "torn", "shattered", "leak"])
    is_refund_query  = any(w in q for w in ["refund", "money back", "return", "replacement", "replace"])
    is_stale_query   = "stale" in q
    is_beans_query   = any(w in q for w in ["coffee", "beans", "bag"])
    is_equip_query   = any(w in q for w in ["grinder", "french press", "scale", "equipment", "brewer"])

    # ── Glow Organics ─────────────────────────────────────────────────────────
    if brand_id == "glow_organics":
        if is_damage_query and days is not None and days > 2:
            return GuardrailResult(
                triggered=True,
                reason=f"Glow Organics requires damaged items to be reported within 48 hours. "
                       f"It has been {days} days since delivery.",
                instruction=(
                    f"GUARDRAIL WARNING: The customer is reporting a broken/damaged item {days} days "
                    f"after delivery. Policy limit is 48 hours (2 days). "
                    f"You MUST politely inform the customer of this limit. "
                    f"Do NOT promise a refund or free replacement. "
                    f"Offer to escalate to senior management and provide a 10% goodwill discount code (GLOW10)."
                ),
            )
        if is_refund_query and days is not None and days > 14:
            return GuardrailResult(
                triggered=True,
                reason=f"Glow Organics return window is 14 days. It has been {days} days since delivery.",
                instruction=(
                    f"GUARDRAIL WARNING: Return requested {days} days after delivery. Policy limit is 14 days. "
                    f"Politely decline the return/refund. Suggest troubleshooting. Do NOT promise a refund."
                ),
            )

    # ── HydroFlask India ──────────────────────────────────────────────────────
    elif brand_id == "hydroflask_india":
        if is_damage_query and days is not None and days > 7:
            return GuardrailResult(
                triggered=True,
                reason=f"HydroFlask India requires damaged items reported within 7 days. "
                       f"It has been {days} days since delivery.",
                instruction=(
                    f"GUARDRAIL WARNING: Damage reported {days} days after delivery. Policy limit is 7 days. "
                    f"You MUST politely decline a free replacement. Offer escalation to management. "
                    f"Do NOT promise a replacement flask."
                ),
            )
        if is_refund_query and not is_damage_query and days is not None and days > 30:
            return GuardrailResult(
                triggered=True,
                reason=f"HydroFlask India return window is 30 days. It has been {days} days since delivery.",
                instruction=(
                    f"GUARDRAIL WARNING: Return requested {days} days after delivery. Policy limit is 30 days. "
                    f"Politely decline the refund/return. Do NOT promise a refund."
                ),
            )

    # ── PureBrew Coffee ───────────────────────────────────────────────────────
    elif brand_id == "purebrew_coffee":
        if is_beans_query and not is_damage_query and not is_stale_query:
            # Straight return on coffee beans — never accepted
            return GuardrailResult(
                triggered=True,
                reason="PureBrew Coffee does not accept returns on perishable coffee beans.",
                instruction=(
                    "GUARDRAIL WARNING: Customer is attempting to return coffee beans. "
                    "PureBrew does NOT accept returns on coffee beans (perishable). "
                    "Explain this policy politely. Do NOT promise a refund."
                ),
            )
        if is_beans_query and (is_damage_query or is_stale_query) and days is not None and days > 3:
            return GuardrailResult(
                triggered=True,
                reason=f"PureBrew requires damaged/stale coffee bags reported within 3 days. "
                       f"It has been {days} days since delivery.",
                instruction=(
                    f"GUARDRAIL WARNING: Damaged/stale beans reported {days} days after delivery. "
                    f"Policy limit is 3 days. Decline the replacement. "
                    f"Offer 10% discount on next purchase (PUREBREW10). Do NOT promise a replacement bag."
                ),
            )
        if is_equip_query and days is not None and days > 10:
            return GuardrailResult(
                triggered=True,
                reason=f"PureBrew equipment return window is 10 days. It has been {days} days since delivery.",
                instruction=(
                    f"GUARDRAIL WARNING: Equipment return requested {days} days after delivery. Limit is 10 days. "
                    f"Decline the return. Suggest troubleshooting. Do NOT promise a refund."
                ),
            )

    # ── No Violation ──────────────────────────────────────────────────────────
    return GuardrailResult(
        triggered=False,
        reason="Customer request is within active brand policies.",
        instruction=(
            "COMPLIANCE REMINDER: Base your reply strictly on the retrieved policies below. "
            "Do not promise anything outside what the policy documents explicitly state. "
            "Be warm, empathetic, concise, and clear about next steps."
        ),
    )
