import { Briefcase, Code2, FolderGit2, GraduationCap, Sparkles } from "lucide-react";

const SUGGESTED_PROMPTS = [
  {
    icon: Code2,
    label: "Technical Skills",
    question: "What technologies and skills does Harpreet know?",
  },
  {
    icon: Briefcase,
    label: "Experience & Internships",
    question: "Tell me about Harpreet's work experience and internships.",
  },
  {
    icon: FolderGit2,
    label: "Projects Built",
    question: "What projects has Harpreet worked on?",
  },
  {
    icon: GraduationCap,
    label: "Education & Certifications",
    question: "What is Harpreet's educational background and certifications?",
  },
];

export default function WelcomeScreen({ onSelectPrompt, disabled }) {
  return (
    <section className="welcome">
      <div className="welcome-badge">
        <Sparkles size={14} />
        <span>Harpreet's Portfolio AI</span>
      </div>

      <h1 className="welcome-title">Ask about Harpreet Singh</h1>
      <p className="welcome-subtitle">
        I answer questions about Harpreet&apos;s skills, projects, work experience,
        education, and certifications directly from his parsed resume data.
      </p>

      <div className="prompt-grid">
        {SUGGESTED_PROMPTS.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.label}
              type="button"
              className="prompt-card"
              disabled={disabled}
              onClick={() => onSelectPrompt(item.question)}
            >
              <span className="prompt-icon">
                <Icon size={16} />
              </span>
              <span className="prompt-text">
                <strong>{item.label}</strong>
                <span>{item.question}</span>
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
