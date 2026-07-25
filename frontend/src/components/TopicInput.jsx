import { useState } from "react";

const EXAMPLE_TOPICS = ["quantum computing", "AI regulation", "F1 2026 season"];

export default function TopicInput({ onSubmit, isLoading }) {
  const [value, setValue] = useState("");
  const [language, setLanguage] = useState("English");

  function handleSubmit(e) {
    e.preventDefault();
    const trimmed = value.trim();
    if (trimmed) onSubmit(trimmed, language);
  }

  function handleChipClick(topic) {
    setValue(topic);
    onSubmit(topic, language);
  }

  return (
    <div>
      <p className="query-eyebrow">Query the wire</p>
      <form className="query-form" onSubmit={handleSubmit}>
        <input
          className="query-input"
          type="text"
          placeholder="Any topic — a company, a technology, a season..."
          value={value}
          onChange={(e) => setValue(e.target.value)}
          disabled={isLoading}
          aria-label="News topic"
        />
        <select
          className="query-language"
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          disabled={isLoading}
          aria-label="News mode"
        >
          <option value="English">English mode</option>
          <option value="Punjabi">Punjabi mode</option>
        </select>
        <button className="query-submit" type="submit" disabled={isLoading || !value.trim()}>
          {isLoading ? "Working…" : "Get digest"}
        </button>
      </form>
      <div className="chip-row">
        {EXAMPLE_TOPICS.map((topic) => (
          <button key={topic} className="chip" onClick={() => handleChipClick(topic)} disabled={isLoading}>
            {topic}
          </button>
        ))}
      </div>
    </div>
  );
}
