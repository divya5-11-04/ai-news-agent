import { useState } from "react";
import "./App.css";
import { Analytics } from "@vercel/analytics/react";
import TopicInput from "./components/TopicInput.jsx";
import DigestResult from "./components/DigestResult.jsx";
import { fetchNewsDigest } from "./api.js";

export default function App() {
  const [digest, setDigest] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(topic, language = "English") {
    setIsLoading(true);
    setError(null);
    try {
      const result = await fetchNewsDigest(topic, language);
      setDigest(result);
    } catch (err) {
      setError(err.message || "Something went wrong reaching the agent.");
      setDigest(null);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1 className="brand">
          <span>Relay</span> // news agent
        </h1>
        <div className="status-bar">
          <span className="live-dot-wrap">
            <span className="live-dot" /> live
          </span>
        </div>
      </header>

      <TopicInput onSubmit={handleSubmit} isLoading={isLoading} />

      {isLoading && <div className="state-panel">Calling the agent — searching, then grounding the summary in what it finds…</div>}

      {error && !isLoading && <div className="state-panel is-error">{error}</div>}

      {digest && !isLoading && !error && <DigestResult digest={digest} />}

      <Analytics />
    </div>
  );
}
