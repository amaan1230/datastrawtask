/**
 * /api/kb — Thin proxy to Python FastAPI backend.
 * Forwards brand list and KB search requests to http://localhost:8000.
 */
import { NextRequest, NextResponse } from 'next/server';

const BACKEND = process.env.AI_BACKEND_URL ?? 'http://localhost:8000';

export async function GET(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const brandId = searchParams.get('brandId');
    const query   = searchParams.get('query');

    let upstreamUrl: string;

    if (!brandId) {
      upstreamUrl = `${BACKEND}/brands`;
    } else if (query) {
      upstreamUrl = `${BACKEND}/kb/search?brand_id=${brandId}&query=${encodeURIComponent(query)}`;
    } else {
      upstreamUrl = `${BACKEND}/brands/${brandId}`;
    }

    const upstream = await fetch(upstreamUrl);
    const data = await upstream.json();

    if (!upstream.ok) {
      return NextResponse.json(data, { status: upstream.status });
    }
    return NextResponse.json(data);
  } catch (error) {
    console.error('[proxy /api/kb] Error:', error);
    return NextResponse.json(
      { error: 'AI backend unavailable. Is the Python FastAPI server running on port 8000?' },
      { status: 503 }
    );
  }
}
