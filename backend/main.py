"""
Datastraw AI Backend — FastAPI Service
---------------------------------------
Run with:  uvicorn backend.main:app --reload --port 8000

Endpoints:
  GET  /health
  GET  /brands               → list all brands
  GET  /brands/{brand_id}    → full brand + policies
  GET  /kb/search            → RAG policy search (brand_id + query params)
  POST /generate-reply       → AI guardrails + LLM orchestration
  GET  /logs                 → fetch all audit logs
  POST /logs                 → create a new log entry
  PUT  /logs/{log_id}        → update log (agent edit / approval)
"""

from __future__ import annotations

import os
import sys
# Add parent directory of 'backend' to sys.path so 'backend.*' imports work from any cwd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import date
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.core import (
    BRANDS, get_brand,
    db_all_logs, db_add_log, db_update_log,
)
from backend.vector_db import search_policies as qdrant_search_policies, init_db as init_qdrant_db
from backend.guardrails import evaluate
from backend.llm import generate

load_dotenv()

app = FastAPI(
    title="Datastraw AI Backend",
    description="AI-powered CX Reply Assistant — guardrails, RAG, LLM orchestration, audit logging.",
    version="1.0.0",
)

@app.on_event("startup")
async def on_startup():
    await init_qdrant_db()

# Allow Next.js dev server (port 3000) and any localhost origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
def health():
    return {"status": "ok", "service": "datastraw-ai-backend"}


# ── Knowledge Base ────────────────────────────────────────────────────────────

@app.get("/brands", tags=["Knowledge Base"])
def list_brands():
    return [{"id": b["id"], "name": b["name"], "description": b["description"]} for b in BRANDS]


@app.get("/brands/{brand_id}", tags=["Knowledge Base"])
def get_brand_detail(brand_id: str):
    brand = get_brand(brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")
    return brand


@app.get("/kb/search", tags=["Knowledge Base"])
async def kb_search(
    brand_id: str,
    query: str,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    brand = get_brand(brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")
    policies = await qdrant_search_policies(brand_id, query, api_key=x_gemini_api_key)
    return {"brand_name": brand["name"], "policies": policies}


# ── AI Reply Generation ───────────────────────────────────────────────────────

class OrderInfo(BaseModel):
    orderId: str
    orderDate: str
    deliveryDate: Optional[str] = None
    status: str
    items: str


class GenerateRequest(BaseModel):
    brandId: str
    customerName: str
    customerMessage: str
    orderInfo: OrderInfo


@app.post("/generate-reply", tags=["AI"])
async def generate_reply(
    req: GenerateRequest,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    brand = get_brand(req.brandId)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    today = date.today().isoformat()

    # 1. RAG — retrieve relevant policy chunks
    api_key = x_gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    matched_policies = await qdrant_search_policies(req.brandId, req.customerMessage, api_key=api_key)
    retrieved_context = "\n\n".join(
        f"[{p['title']}]: {p['content']}" for p in matched_policies
    ) or "No specific policies matched."

    # 2. Guardrails — deterministic pre-check (runs BEFORE the LLM)
    guardrail = evaluate(req.brandId, req.customerMessage, req.orderInfo.deliveryDate)

    # 3. Build system prompt
    system_prompt = (
        f"You are a Customer Experience (CX) AI assistant for the brand \"{brand['name']}\".\n"
        f"Your task is to draft a professional, warm, and concise reply for the CX agent to send "
        f"to the customer.\n\n"
        f"Customer Name: {req.customerName}\n"
        f"Brand: {brand['name']} — {brand['description']}\n"
        f"Order ID: {req.orderInfo.orderId} | Status: {req.orderInfo.status}\n"
        f"Items: {req.orderInfo.items}\n"
        f"Delivery Date: {req.orderInfo.deliveryDate or 'N/A'} | Today: {today}\n\n"
        f"Retrieved Brand Policies:\n{retrieved_context}\n\n"
        f"--- GUARDRAIL INSTRUCTION ---\n{guardrail.instruction}\n"
        f"--- END GUARDRAIL ---\n\n"
        f"Draft a reply. Call the customer by their first name. Keep it 2-4 sentences. "
        f"Be warm and professional."
    )

    # 4. LLM call (Gemini or heuristic fallback)
    api_key = x_gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    reply_text = await generate(system_prompt, api_key=api_key or None)

    return {
        "brandName": brand["name"],
        "response": reply_text,
        "retrievedContext": retrieved_context,
        "guardrailsTriggered": guardrail.triggered,
        "guardrailDetails": guardrail.reason,
        "prompt": system_prompt,
    }


# ── Audit Logs ────────────────────────────────────────────────────────────────

class CreateLogRequest(BaseModel):
    brand: str
    customerName: str
    customerMessage: str
    retrievedContext: str
    aiResponse: str


class UpdateLogRequest(BaseModel):
    agentEditedResponse: Optional[str] = None
    finalResponse: Optional[str] = None
    status: str


@app.get("/logs", tags=["Logs"])
def get_logs():
    return db_all_logs()


@app.post("/logs", tags=["Logs"])
def create_log(req: CreateLogRequest):
    return db_add_log(req.model_dump())


@app.put("/logs/{log_id}", tags=["Logs"])
def update_log(log_id: str, req: UpdateLogRequest):
    updated = db_update_log(log_id, req.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Log entry not found")
    return updated
