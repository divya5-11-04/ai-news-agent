export default function CitationChip({ index, isHighlighted, onHover }) {
  return (
    <a
      href={`#source-${index}`}
      className={`citation-chip${isHighlighted ? " is-highlighted" : ""}`}
      onMouseEnter={() => onHover(index)}
      onMouseLeave={() => onHover(null)}
      aria-label={`Jump to source ${index}`}
    >
      {index}
    </a>
  );
}
