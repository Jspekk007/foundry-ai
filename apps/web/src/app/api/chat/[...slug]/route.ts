import { NextRequest, NextResponse } from "next/server";

const BACKEND_API_URL = process.env.BACKEND_API_URL;
const CONVERSATIONS_PATH = "/api/v1/conversations";

async function proxyRequest(
  request: NextRequest,
  path: string,
  init?: RequestInit
) {
  if (!BACKEND_API_URL) {
    return NextResponse.json(
      { detail: "Backend configuration is missing." },
      { status: 500 }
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
      "Content-Type": "application/json",
      ...init?.headers,
    },
    body: init?.body ?? (request.method !== "GET" && request.method !== "HEAD" ? await request.text() : undefined),
    cache: "no-store",
    signal: AbortSignal.timeout(120_000),
  });

  // Handle 204 No Content - no body to parse
  if (response.status === 204) {
    return new NextResponse(null, { status: 204 });
  }

  const data = await response.json().catch(() => null);
  return NextResponse.json(data, { status: response.status });
}

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> }
) {
  try {
    const { slug } = await params;
    const path = slug.join("/");
    
    // Handle /api/chat/conversations -> /api/v1/conversations
    // Handle /api/chat/conversations/123 -> /api/v1/conversations/123
    // Handle /api/chat/conversations/123/messages -> /api/v1/conversations/123/messages
    const backendPath = path.startsWith("conversations") 
      ? `${CONVERSATIONS_PATH}/${path.slice("conversations/".length)}`
      : CONVERSATIONS_PATH;

    return proxyRequest(request, backendPath);
  } catch (error) {
    const isTimeout = error instanceof Error && error.name === "TimeoutError";
    return NextResponse.json(
      {
        detail: isTimeout
          ? "The request timed out."
          : "Unable to communicate with the backend.",
      },
      { status: isTimeout ? 504 : 502 }
    );
  }
}

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> }
) {
  try {
    const { slug } = await params;
    const path = slug.join("/");
    
    const backendPath = path.startsWith("conversations") 
      ? `${CONVERSATIONS_PATH}/${path.slice("conversations/".length)}`
      : CONVERSATIONS_PATH;

    return proxyRequest(request, backendPath, {
      body: await request.text(),
    });
  } catch (error) {
    const isTimeout = error instanceof Error && error.name === "TimeoutError";
    return NextResponse.json(
      {
        detail: isTimeout
          ? "The request timed out."
          : "Unable to communicate with the backend.",
      },
      { status: isTimeout ? 504 : 502 }
    );
  }
}

export async function DELETE(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> }
) {
  try {
    const { slug } = await params;
    const path = slug.join("/");
    
    const backendPath = path.startsWith("conversations") 
      ? `${CONVERSATIONS_PATH}/${path.slice("conversations/".length)}`
      : CONVERSATIONS_PATH;

    return proxyRequest(request, backendPath, {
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
      { status: isTimeout ? 504 : 502 }
    );
  }
}
