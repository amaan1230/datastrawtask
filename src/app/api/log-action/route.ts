/**
 * /api/log-action — Thin proxy to Python FastAPI backend.
 * All logging and database operations are handled by backend/main.py.
 */
import { NextRequest, NextResponse } from 'next/server';

const BACKEND = process.env.AI_BACKEND_URL ?? 'http://localhost:8000';

export async function GET() {
  try {
    const upstream = await fetch(`${BACKEND}/logs`);
    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  } catch (error) {
    console.error('[proxy /api/log-action GET] Error:', error);
    return NextResponse.json(
      { error: 'AI backend unavailable. Is the Python FastAPI server running on port 8000?' },
      { status: 503 }
    );
  }
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const upstream = await fetch(`${BACKEND}/logs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  } catch (error) {
    console.error('[proxy /api/log-action POST] Error:', error);
    return NextResponse.json(
      { error: 'AI backend unavailable. Is the Python FastAPI server running on port 8000?' },
      { status: 503 }
    );
  }
}

export async function PUT(req: NextRequest) {
  try {
    const body = await req.json();
    const { id, ...rest } = body;
    if (!id) {
      return NextResponse.json({ error: 'Missing log ID' }, { status: 400 });
    }
    const upstream = await fetch(`${BACKEND}/logs/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(rest),
    });
    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  } catch (error) {
    console.error('[proxy /api/log-action PUT] Error:', error);
    return NextResponse.json(
      { error: 'AI backend unavailable. Is the Python FastAPI server running on port 8000?' },
      { status: 503 }
    );
  }
}
