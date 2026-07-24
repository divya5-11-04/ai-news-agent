function timeAgo(dateStr) {
  if (!dateStr) return "undated";
  const then = new Date(dateStr);
  if (Number.isNaN(then.getTime())) return dateStr;
  const hours = Math.max(1, Math.round((Date.now() - then.getTime()) / 36e5));
  if (hours < 24) return `${hours}h ago`;
  return `${Math.round(hours / 24)}d ago`;
}

export default function SourceList({ sources, highlighted, onHighlight }) {
  return (
    <div>
      <p className="section-label">Sources ({sources.length})</p>
      <div className="sources">
        {sources.map((source, i) => {
          const index = i + 1;
          return (
            <a
              key={source.url || index}
              id={`source-${index}`}
              href={source.url}
              target="_blank"
              rel="noreferrer"
              className={`source-card${highlighted === index ? " is-highlighted" : ""}`}
              onMouseEnter={() => onHighlight(index)}
              onMouseLeave={() => onHighlight(null)}
            >
              <span className="source-index">[{index}]</span>
              <span className="source-body">
                <p className="source-title">{source.title}</p>
                <span className="source-meta">
                  {source.source} · {timeAgo(source.published_at)}
                </span>
              </span>
            </a>
          );
        })}
      </div>
    </div>
  );
}
