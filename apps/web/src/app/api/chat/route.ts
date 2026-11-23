import { NextRequest, NextResponse } from "next/server";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();

    if (typeof body.message !== "string" || !body.message.trim()) {
      return NextResponse.json(
        { detail: "A message is required." },
        { status: 400 },
      );
    }

    const backendUrl = process.env.BACKEND_API_URL;
    const chatPath = process.env.BACKEND_CHAT_PATH;

    if (!backendUrl || !chatPath) {
      return NextResponse.json(
        { detail: "Backend configuration is missing." },
        { status: 500 },
      );
    }

    const response = await fetch(new URL(chatPath, backendUrl), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        messages: [
          {
            role: "user",
            content: body.message.trim(),
          },
        ],
      }),
      cache: "no-store",
      signal: AbortSignal.timeout(120_000),
    });

    const data = await response.json();

    return NextResponse.json(data, {
      status: response.status,
    });
  } catch (error) {
    const isTimeout = error instanceof Error && error.name === "TimeoutError";

    return NextResponse.json(
      {
        detail: isTimeout
          ? "The AI request timed out."
          : "Unable to communicate with the AI backend.",
      },
      {
        status: isTimeout ? 504 : 502,
      },
    );
  }
}
