const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

/**
 * Checks whether the FastAPI backend (`GET /`) is reachable.
 * In dev mode without VITE_API_BASE_URL, uses Vite proxy `/api/health` -> `/`.
 */
export async function checkBackendHealth(signal) {
  const endpoint = API_BASE ? `${API_BASE}/` : "/api/health";
  const response = await fetch(endpoint, { method: "GET", signal });

  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`);
  }

  return response.json();
}

/**
 * Sends a question to `POST /chat` (`{ question }`) and streams SSE tokens
 * emitted as `data: {"token": "..."}` until `data: [DONE]`.
 */
export async function streamChatQuestion({ question, signal, onToken }) {
  const response = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify({ question }),
    signal,
  });

  if (!response.ok) {
    const detail = await response.text().catch(() => "");
    throw new Error(detail || `Request failed with status ${response.status}`);
  }

  if (!response.body) {
    throw new Error("Streaming response body is unavailable.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  const processEventBlock = (rawBlock) => {
    const lines = rawBlock.split(/\r?\n/);
    for (const line of lines) {
      if (!line.startsWith("data:")) continue;
      const payload = line.slice(5).trim();
      if (!payload) continue;
      if (payload === "[DONE]") return true;

      try {
        const parsed = JSON.parse(payload);
        if (typeof parsed.token === "string" && parsed.token.length > 0) {
          onToken(parsed.token);
        }
      } catch {
        // Ignore malformed partial chunks that aren't valid JSON frames
      }
    }
    return false;
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split(/\r?\n\r?\n/);
    buffer = events.pop() ?? "";

    for (const eventBlock of events) {
      const shouldStop = processEventBlock(eventBlock);
      if (shouldStop) return;
    }
  }

  buffer += decoder.decode();
  if (buffer.trim()) {
    processEventBlock(buffer);
  }
}
