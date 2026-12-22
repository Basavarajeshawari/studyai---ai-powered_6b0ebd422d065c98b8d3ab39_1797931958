import { useState } from "react";
import { FileText, Trash2, Upload } from "lucide-react";
import { deleteMaterial, uploadMaterialFile, uploadMaterialText } from "../api/client";

export default function UploadPage({
  materials,
  onUploaded,
  onSelectMaterial,
  onDeleted,
}) {
  const [mode, setMode] = useState("file");
  const [title, setTitle] = useState("");
  const [file, setFile] = useState(null);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [deletingId, setDeletingId] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    setLoading(true);
    try {
      let created;
      if (mode === "file") {
        if (!file) throw new Error("Please choose a PDF, DOCX, or TXT file.");
        created = await uploadMaterialFile(file, title);
      } else {
        if (!text.trim()) throw new Error("Please paste some study text.");
        created = await uploadMaterialText(text, title);
      }
      setTitle("");
      setFile(null);
      setText("");
      setSuccess(`Saved "${created.title}" (${created.id}) — ${created.word_count} words extracted.`);
      onUploaded(created);
    } catch (err) {
      setError(err.response?.data?.error || err.message || "Upload failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (e, materialId, materialTitle) => {
    e.stopPropagation();
    if (!window.confirm(`Delete "${materialTitle}" and its generated summaries/quizzes?`)) {
      return;
    }
    setError("");
    setSuccess("");
    setDeletingId(materialId);
    try {
      await deleteMaterial(materialId);
      onDeleted(materialId);
      setSuccess(`Deleted "${materialTitle}".`);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to delete material.");
    } finally {
      setDeletingId("");
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
      <div className="card">
        <div className="card-title">
          <Upload size={18} /> Add Study Material
        </div>

        <div style={{ display: "flex", gap: "0.6rem", marginBottom: "1rem" }}>
          <button
            type="button"
            className={`btn ${mode === "file" ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setMode("file")}
          >
            Upload File (PDF / DOCX / TXT)
          </button>
          <button
            type="button"
            className={`btn ${mode === "text" ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setMode("text")}
          >
            Paste Notes
          </button>
        </div>

        {error && <div className="alert-error">{error}</div>}
        {success && (
          <div className="badge badge-success" style={{ marginBottom: "1rem", padding: "0.6rem 0.9rem" }}>
            {success}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div>
            <label style={{ display: "block", marginBottom: "0.35rem", fontSize: "0.85rem" }}>
              Title (optional)
            </label>
            <input
              className="input"
              placeholder="e.g., Operating Systems - Deadlocks"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>

          {mode === "file" ? (
            <div>
              <label style={{ display: "block", marginBottom: "0.35rem", fontSize: "0.85rem" }}>
                Select Document (.pdf, .docx, .txt)
              </label>
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                className="input"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </div>
          ) : (
            <div>
              <label style={{ display: "block", marginBottom: "0.35rem", fontSize: "0.85rem" }}>
                Study Notes / Textbook Excerpt
              </label>
              <textarea
                rows={7}
                className="textarea"
                placeholder="Paste your lecture notes or chapter text here (minimum 30 characters)..."
                value={text}
                onChange={(e) => setText(e.target.value)}
              />
            </div>
          )}

          <div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Processing..." : "Extract & Save Material"}
            </button>
          </div>
        </form>
      </div>

      <div className="card">
        <div className="card-title">
          <FileText size={18} /> Saved Study Materials ({materials.length})
        </div>
        {!materials.length ? (
          <p style={{ color: "var(--text-muted)" }}>No materials uploaded yet.</p>
        ) : (
          <div className="grid-2">
            {materials.map((m) => (
              <div
                key={m.id}
                className="card"
                style={{ background: "var(--surface-elevated)", cursor: "pointer" }}
                onClick={() => onSelectMaterial(m.id)}
              >
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.5rem" }}>
                  <strong>{m.title}</strong>
                  <span className="badge">{m.source_type?.toUpperCase()}</span>
                </div>
                <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "0.75rem" }}>
                  {m.preview}
                </p>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                  <span>ID: {m.id} · {m.word_count} words</span>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{
                      padding: "0.3rem 0.6rem",
                      fontSize: "0.78rem",
                      color: "#fca5a5",
                      borderColor: "rgba(239, 68, 68, 0.4)",
                    }}
                    disabled={deletingId === m.id}
                    onClick={(e) => handleDelete(e, m.id, m.title)}
                  >
                    <Trash2 size={13} />
                    {deletingId === m.id ? "Deleting..." : "Delete"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
