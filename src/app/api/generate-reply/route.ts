/**
 * /api/generate-reply — Thin proxy to Python FastAPI backend.
 * All AI logic (guardrails, RAG, LLM orchestration) lives in backend/main.py.
 */
import { NextRequest, NextResponse } from 'next/server';

const BACKEND = process.env.AI_BACKEND_URL ?? 'http://localhost:8000';

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();

    // Forward the optional Gemini API key from the frontend header
    const geminiKey = req.headers.get('Gemini-Api-Key') ?? '';

    const upstream = await fetch(`${BACKEND}/generate-reply`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(geminiKey ? { 'x-gemini-api-key': geminiKey } : {}),
      },
      body: JSON.stringify({
        brandId:         body.brandId,
        customerName:    body.customerName,
        customerMessage: body.customerMessage,
        orderInfo:       body.orderInfo,
      }),
    });

    const data = await upstream.json();
    if (!upstream.ok) {
      return NextResponse.json(data, { status: upstream.status });
    }
    return NextResponse.json(data);
  } catch (error) {
    console.error('[proxy /api/generate-reply] Error:', error);
    return NextResponse.json(
      { error: 'AI backend unavailable. Is the Python FastAPI server running on port 8000?' },
      { status: 503 }
    );
  }
}
