import { useState } from "react";
import { AlertCircle, Bot, Check, Copy, RotateCcw, User } from "lucide-react";
import MarkdownContent from "./MarkdownContent";

export default function ChatMessage({ message, onRetry }) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";

  const handleCopy = async () => {
    if (!message.content) return;
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard access denied
    }
  };

  return (
    <article className={`message-row ${isUser ? "is-user" : "is-assistant"}`}>
      <div className="message-avatar" aria-hidden="true">
        {isUser ? <User size={16} /> : <Bot size={16} />}
      </div>

      <div className="message-body">
        <div className="message-meta">
          <span className="message-author">
            {isUser ? "You" : "Harpreet's Assistant"}
          </span>
          {message.timestamp && (
            <span className="message-time">{message.timestamp}</span>
          )}
        </div>

        <div className={`message-bubble ${message.error ? "has-error" : ""}`}>
          {isUser ? (
            <p className="user-text">{message.content}</p>
          ) : (
            <>
              {message.content ? (
                <div className={message.isStreaming ? "streaming-wrap" : ""}>
                  <MarkdownContent content={message.content} />
                  {message.isStreaming && (
                    <span className="stream-cursor" aria-hidden="true" />
                  )}
                </div>
              ) : message.isStreaming ? (
                <div className="typing-indicator" aria-label="Thinking">
                  <span />
                  <span />
                  <span />
                </div>
              ) : null}

              {message.error && (
                <div className="error-banner" role="alert">
                  <AlertCircle size={15} />
                  <span>{message.error}</span>
                  {onRetry && (
                    <button
                      type="button"
                      className="retry-btn"
                      onClick={() => onRetry(message.question)}
                    >
                      <RotateCcw size={13} />
                      Retry
                    </button>
                  )}
                </div>
              )}
            </>
          )}
        </div>

        {!isUser && !message.isStreaming && message.content && (
          <div className="message-actions">
            <button
              type="button"
              className="action-btn"
              onClick={handleCopy}
              title="Copy response"
            >
              {copied ? <Check size={13} /> : <Copy size={13} />}
              <span>{copied ? "Copied" : "Copy"}</span>
            </button>
          </div>
        )}
      </div>
    </article>
  );
}
