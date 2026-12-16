import { NextRequest, NextResponse } from "next/server";

const BACKEND_API_URL = process.env.BACKEND_API_URL;
const CONVERSATIONS_PATH = "/api/v1/conversations";

function getBackendPath(slug: string[]): string {
  const path = slug.join("/");
  if (path === "conversations" || path.startsWith("conversations/")) {
    return `${CONVERSATIONS_PATH}${path.slice("conversations".length)}`;
  }
  if (path === "knowledge" || path.startsWith("knowledge/")) {
    return `/api/v1/${path}`;
  }
  if (path === "generations" || path.startsWith("generations/")) {
    return `/api/v1/${path}`;
  }
  return CONVERSATIONS_PATH;
}

async function proxyRequest(
  request: NextRequest,
  path: string,
  init?: RequestInit,
) {
  if (!BACKEND_API_URL) {
    return NextResponse.json(
      { detail: "Backend configuration is missing." },
      { status: 500 },
    );
  }

  const url = new URL(path, BACKEND_API_URL);

  // Forward query parameters
  request.nextUrl.searchParams.forEach((value, key) => {
    url.searchParams.append(key, value);
  });

  const response = await fetch(url, {
    method: request.method,
    headers: {
      ...(request.headers.get("content-type")
        ? { "Content-Type": request.headers.get("content-type")! }
        : {}),
      ...init?.headers,
    },
    body:
      init?.body ??
      (request.method !== "GET" && request.method !== "HEAD"
        ? await request.arrayBuffer()
        : undefined),
    cache: "no-store",
    signal: AbortSignal.timeout(
      path.endsWith("/messages/stream") ? 300_000 : 120_000,
    ),
  });

  // Handle 204 No Content - no body to parse
  if (response.status === 204) {
    return new NextResponse(null, { status: 204 });
  }

  if (response.headers.get("content-type")?.includes("application/x-ndjson")) {
    const headers = new Headers();
    for (const header of [
      "content-type",
      "cache-control",
      "x-accel-buffering",
    ]) {
      const value = response.headers.get(header);
      if (value) headers.set(header, value);
    }
    return new NextResponse(response.body, {
      status: response.status,
      headers,
    });
  }

  const data = await response.json().catch(() => null);
  return NextResponse.json(data, { status: response.status });
}

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> },
) {
  try {
    const { slug } = await params;
    return await proxyRequest(request, getBackendPath(slug));
  } catch (error) {
    const isTimeout = error instanceof Error && error.name === "TimeoutError";
    return NextResponse.json(
      {
        detail: isTimeout
          ? "The request timed out."
          : "Unable to communicate with the backend.",
      },
      { status: isTimeout ? 504 : 502 },
    );
  }
}

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> },
) {
  try {
    const { slug } = await params;
    return await proxyRequest(request, getBackendPath(slug));
  } catch (error) {
    const isTimeout = error instanceof Error && error.name === "TimeoutError";
    return NextResponse.json(
      {
        detail: isTimeout
          ? "The request timed out."
          : "Unable to communicate with the backend.",
      },
      { status: isTimeout ? 504 : 502 },
    );
  }
}

export async function PUT(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> },
) {
  try {
    const { slug } = await params;
    return await proxyRequest(request, getBackendPath(slug));
  } catch (error) {
    const isTimeout = error instanceof Error && error.name === "TimeoutError";
    return NextResponse.json(
      {
        detail: isTimeout
          ? "The request timed out."
          : "Unable to communicate with the backend.",
      },
      { status: isTimeout ? 504 : 502 },
    );
  }
}

export async function DELETE(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> },
) {
  try {
    const { slug } = await params;
    return await proxyRequest(request, getBackendPath(slug), {
      method: "DELETE",
    });
  } catch (error) {
    const isTimeout = error instanceof Error && error.name === "TimeoutError";
    return NextResponse.json(
      {
        detail: isTimeout
          ? "The request timed out."
          : "Unable to communicate with the backend.",
      },
      { status: isTimeout ? 504 : 502 },
    );
  }
}
