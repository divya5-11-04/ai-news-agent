import { useState } from "react";
import CitationChip from "./CitationChip.jsx";
import SourceList from "./SourceList.jsx";

function formatGeneratedAt(iso) {
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export default function DigestResult({ digest }) {
  const [highlighted, setHighlighted] = useState(null);
  const { topic, summary, key_points, sources, generated_at, cached } = digest;

  return (
    <div className="digest">
      <div className="status-bar" style={{ marginBottom: 8 }}>
        <span className={`cache-badge ${cached ? "is-cached" : "is-fresh"}`}>
          {cached ? "cached" : "freshly generated"}
        </span>
      </div>
      <p className="digest-label">Dispatch</p>
      <h2 className="digest-topic">{topic}</h2>
      <p className="digest-meta">
        {formatGeneratedAt(generated_at)} · {sources.length} source{sources.length === 1 ? "" : "s"}
      </p>

      <p className="summary">{summary}</p>

      {key_points.length > 0 && (
        <>
          <p className="section-label">Key points</p>
          <ul className="key-points">
            {key_points.map((point, i) => (
              <li className="key-point" key={i}>
                <span className="key-point-arrow">→</span>
                <span>
                  {point.text}
                  {point.source_indices.map((idx) => (
                    <CitationChip
                      key={idx}
                      index={idx}
                      isHighlighted={highlighted === idx}
                      onHover={setHighlighted}
                    />
                  ))}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}

      {sources.length > 0 && (
        <SourceList sources={sources} highlighted={highlighted} onHighlight={setHighlighted} />
      )}
    </div>
  );
}
