import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { fetchSummaries, generateSummary } from "../api/client";

export default function SummaryPage({ materialId }) {
  const [summaries, setSummaries] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!materialId) return;
    fetchSummaries(materialId)
      .then(setSummaries)
      .catch(() => setSummaries([]));
  }, [materialId]);

  const handleGenerate = async () => {
    if (!materialId) return;
    setLoading(true);
    setError("");
    try {
      const created = await generateSummary(materialId);
      setSummaries((prev) => [created, ...prev]);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to generate summary.");
    } finally {
      setLoading(false);
    }
  };

  const active = summaries[0];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h3 style={{ fontSize: "1.05rem" }}>Structured AI Summary</h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            Topic overview, key concepts, definitions, core principles, and quick revision points.
          </p>
        </div>
        <button className="btn btn-primary" onClick={handleGenerate} disabled={!materialId || loading}>
          <Sparkles size={16} />
          {loading ? "Generating Summary..." : "Generate Summary"}
        </button>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {!active ? (
        <div className="card" style={{ color: "var(--text-muted)" }}>
          {materialId
            ? 'Click "Generate Summary" to create structured revision notes for this material.'
            : "Please upload or select a study material first."}
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div className="card">
            <div className="card-title">Topic Overview</div>
            <p>{active.topic_overview}</p>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="card-title">Key Concepts</div>
              <ul style={{ paddingLeft: "1.25rem", display: "flex", flexDirection: "column", gap: "0.45rem" }}>
                {active.key_concepts?.map((c, idx) => (
                  <li key={idx}>{c}</li>
                ))}
              </ul>
            </div>

            <div className="card">
              <div className="card-title">Core Principles</div>
              <ul style={{ paddingLeft: "1.25rem", display: "flex", flexDirection: "column", gap: "0.45rem" }}>
                {active.core_principles?.map((p, idx) => (
                  <li key={idx}>{p}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="card">
            <div className="card-title">Key Definitions</div>
            <div className="grid-2">
              {active.definitions?.map((d, idx) => (
                <div key={idx} className="card" style={{ background: "var(--surface-elevated)" }}>
                  <strong style={{ color: "var(--accent)" }}>{d.term}</strong>
                  <p style={{ fontSize: "0.9rem", marginTop: "0.25rem" }}>{d.definition}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <div className="card-title">Quick Revision Points</div>
            <ul style={{ paddingLeft: "1.25rem", display: "flex", flexDirection: "column", gap: "0.4rem" }}>
              {active.quick_revision_points?.map((pt, idx) => (
                <li key={idx}>{pt}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
