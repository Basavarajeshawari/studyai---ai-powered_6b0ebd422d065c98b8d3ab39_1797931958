export default function MaterialSelector({
  materials,
  selectedId,
  onSelect,
}) {
  if (!materials.length) {
    return (
      <span className="badge badge-warning">
        No materials uploaded yet — upload one first
      </span>
    );
  }

  return (
    <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
      <label
        htmlFor="material-select"
        style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}
      >
        Active Material:
      </label>
      <select
        id="material-select"
        className="select"
        style={{ width: "auto", minWidth: "230px" }}
        value={selectedId || ""}
        onChange={(e) => onSelect(e.target.value)}
      >
        {materials.map((m) => (
          <option key={m.id} value={m.id}>
            {m.title} ({m.word_count} words)
          </option>
        ))}
      </select>
    </div>
  );
}
