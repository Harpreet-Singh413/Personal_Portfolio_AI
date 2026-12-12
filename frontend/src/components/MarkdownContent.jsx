import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const BR_REGEX = /<br\s*\/?>/gi;

function renderWithLineBreaks(children) {
  return React.Children.map(children, (child) => {
    if (typeof child === "string") {
      if (!BR_REGEX.test(child)) return child;
      BR_REGEX.lastIndex = 0;
      const parts = child.split(BR_REGEX);
      return parts.map((part, idx) => (
        <React.Fragment key={idx}>
          {part}
          {idx < parts.length - 1 && <br />}
        </React.Fragment>
      ));
    }

    if (React.isValidElement(child) && child.props?.children) {
      return React.cloneElement(child, {
        children: renderWithLineBreaks(child.props.children),
      });
    }

    return child;
  });
}

/**
 * Renders GitHub-Flavored Markdown (tables, lists, headings, code blocks, links)
 * safely for streaming assistant responses.
 */
export default function MarkdownContent({ content }) {
  if (!content) return null;

  return (
    <div className="md-root">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          table: ({ children }) => (
            <div className="md-table-wrap">
              <table className="md-table">{children}</table>
            </div>
          ),
          th: ({ children }) => <th>{renderWithLineBreaks(children)}</th>,
          td: ({ children }) => <td>{renderWithLineBreaks(children)}</td>,
          p: ({ children }) => <p>{renderWithLineBreaks(children)}</p>,
          li: ({ children }) => <li>{renderWithLineBreaks(children)}</li>,
          a: ({ href, children }) => (
            <a
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className="md-link"
            >
              {children}
            </a>
          ),
          code: ({ className, children, ...props }) => {
            const isBlock = Boolean(className);
            if (!isBlock) {
              return (
                <code className="inline-code" {...props}>
                  {children}
                </code>
              );
            }
            return (
              <code className={className} {...props}>
                {children}
              </code>
            );
          },
          pre: ({ children }) => <pre className="md-pre">{children}</pre>,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
