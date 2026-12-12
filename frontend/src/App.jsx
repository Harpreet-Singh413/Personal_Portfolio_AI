import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  Moon,
  RefreshCw,
  Square,
  Sun,
  Terminal,
  Trash2,
  Wifi,
  WifiOff,
} from "lucide-react";
import { checkBackendHealth, streamChatQuestion } from "./api/chat";
import ChatMessage from "./components/ChatMessage";
import WelcomeScreen from "./components/WelcomeScreen";

function formatTime() {
  return new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function createId() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

function getInitialTheme() {
  try {
    const saved = localStorage.getItem("portfolio-theme");
    if (saved === "light" || saved === "dark") return saved;
    if (window.matchMedia?.("(prefers-color-scheme: light)").matches) {
      return "light";
    }
  } catch {
    // Ignore storage errors
  }
  return "dark";
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [backendStatus, setBackendStatus] = useState("checking"); // "checking" | "online" | "offline"
  const [theme, setTheme] = useState(getInitialTheme);

  const abortRef = useRef(null);
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const verifyBackend = useCallback(async () => {
    setBackendStatus("checking");
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 3500);
    try {
      await checkBackendHealth(controller.signal);
      setBackendStatus("online");
    } catch {
      setBackendStatus("offline");
    } finally {
      clearTimeout(timeoutId);
    }
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("portfolio-theme", theme);
    } catch {
      // Ignore storage errors
    }
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  useEffect(() => {
    verifyBackend();
  }, [verifyBackend]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    const nextHeight = Math.min(el.scrollHeight, 160);
    el.style.height = `${nextHeight}px`;
    el.style.overflowY = el.scrollHeight > 160 ? "auto" : "hidden";
  }, [input]);

  const stopStreaming = () => {
    abortRef.current?.abort();
  };

  const sendQuestion = async (rawQuestion) => {
    const question = rawQuestion.trim();
    if (!question || isStreaming) return;

    const userMessage = {
      id: createId(),
      role: "user",
      content: question,
      timestamp: formatTime(),
    };

    const assistantId = createId();
    const assistantPlaceholder = {
      id: assistantId,
      role: "assistant",
      content: "",
      question,
      isStreaming: true,
      timestamp: formatTime(),
    };

    setMessages((prev) => [...prev, userMessage, assistantPlaceholder]);
    setInput("");
    setIsStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChatQuestion({
        question,
        signal: controller.signal,
        onToken: (token) => {
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === assistantId
                ? { ...msg, content: msg.content + token }
                : msg
            )
          );
        },
      });

      setBackendStatus("online");
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === assistantId
            ? {
                ...msg,
                isStreaming: false,
                content:
                  msg.content ||
                  "No response was returned from the assistant.",
              }
            : msg
        )
      );
    } catch (err) {
      const wasAborted = err?.name === "AbortError";
      setMessages((prev) =>
        prev.map((msg) => {
          if (msg.id !== assistantId) return msg;
          if (wasAborted) {
            return {
              ...msg,
              isStreaming: false,
              content: msg.content || "_Generation stopped._",
            };
          }
          return {
            ...msg,
            isStreaming: false,
            error:
              err?.message ||
              "Could not reach the FastAPI backend. Ensure uvicorn is running.",
          };
        })
      );
      if (!wasAborted) {
        setBackendStatus("offline");
      }
    } finally {
      abortRef.current = null;
      setIsStreaming(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendQuestion(input);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendQuestion(input);
    }
  };

  const handleClearChat = () => {
    if (isStreaming) {
      stopStreaming();
    }
    setMessages([]);
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <Terminal size={17} />
          </div>
          <div>
            <div className="brand-title">Harpreet Singh</div>
            <div className="brand-sub">Portfolio AI Chatbot</div>
          </div>
        </div>

        <div className="topbar-controls">
          <button
            type="button"
            className="theme-btn"
            onClick={toggleTheme}
            aria-label={
              theme === "dark" ? "Switch to light theme" : "Switch to dark theme"
            }
            title={
              theme === "dark" ? "Switch to light theme" : "Switch to dark theme"
            }
          >
            {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
          </button>

          <button
            type="button"
            className={`status-pill is-${backendStatus}`}
            onClick={verifyBackend}
            title="Click to re-check FastAPI backend status"
          >
            {backendStatus === "online" ? (
              <Wifi size={13} />
            ) : backendStatus === "offline" ? (
              <WifiOff size={13} />
            ) : (
              <RefreshCw size={13} className="spin" />
            )}
            <span>
              {backendStatus === "online"
                ? "API Connected"
                : backendStatus === "offline"
                  ? "API Offline"
                  : "Checking API"}
            </span>
          </button>

          {messages.length > 0 && (
            <button
              type="button"
              className="clear-btn"
              onClick={handleClearChat}
              title="Clear conversation"
            >
              <Trash2 size={14} />
              <span>Clear</span>
            </button>
          )}
        </div>
      </header>

      <main className="chat-main">
        <div className="chat-container">
          {messages.length === 0 ? (
            <WelcomeScreen
              onSelectPrompt={sendQuestion}
              disabled={isStreaming}
            />
          ) : (
            <div className="message-list" role="log" aria-live="polite">
              {messages.map((msg) => (
                <ChatMessage
                  key={msg.id}
                  message={msg}
                  onRetry={!isStreaming ? sendQuestion : undefined}
                />
              ))}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>
      </main>

      <footer className="composer-wrap">
        <form className="composer" onSubmit={handleSubmit}>
          <textarea
            ref={textareaRef}
            rows={1}
            className="composer-input"
            placeholder="Ask anything about Harpreet's skills, projects, or experience..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isStreaming}
            aria-label="Ask a question about Harpreet Singh"
          />

          {isStreaming ? (
            <button
              type="button"
              className="send-btn is-stop"
              onClick={stopStreaming}
              aria-label="Stop generating"
              title="Stop generating"
            >
              <Square size={15} fill="currentColor" />
            </button>
          ) : (
            <button
              type="submit"
              className="send-btn"
              disabled={!input.trim()}
              aria-label="Send message"
              title="Send message"
            >
              <ArrowUp size={17} />
            </button>
          )}
        </form>

        <p className="composer-hint">
          Responses stream live from <code>POST /chat</code> and strictly reflect
          Harpreet Singh&apos;s resume. Press <kbd>Enter</kbd> to send,{" "}
          <kbd>Shift + Enter</kbd> for a new line.
        </p>
      </footer>
    </div>
  );
}
