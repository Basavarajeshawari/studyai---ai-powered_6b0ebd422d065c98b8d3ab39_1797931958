import { useEffect, useState } from "react";
import { CalendarDays, Clock, Sparkles } from "lucide-react";
import { fetchSchedules, generateSchedule } from "../api/client";

export default function SchedulePage({ materialId }) {
  const [schedules, setSchedules] = useState([]);
  const [examDate, setExamDate] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!materialId) return;
    fetchSchedules(materialId)
      .then(setSchedules)
      .catch(() => setSchedules([]));
  }, [materialId]);

  const handleGenerate = async () => {
    if (!materialId) return;
    setLoading(true);
    setError("");
    try {
      const created = await generateSchedule(materialId, examDate);
      setSchedules((prev) => [created, ...prev]);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to generate schedule.");
    } finally {
      setLoading(false);
    }
  };

  const active = schedules[0];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h3 style={{ fontSize: "1.05rem" }}>7-Day Adaptive Study Schedule</h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            Prioritizes your weak quiz topics and optional exam date.
          </p>
        </div>

        <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", flexWrap: "wrap" }}>
          <input
            type="date"
            className="input"
            style={{ width: "auto" }}
            value={examDate}
            onChange={(e) => setExamDate(e.target.value)}
          />
          <button className="btn btn-primary" onClick={handleGenerate} disabled={!materialId || loading}>
            <Sparkles size={16} />
            {loading ? "Building Plan..." : "Generate 7-Day Plan"}
          </button>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {!active ? (
        <div className="card" style={{ color: "var(--text-muted)" }}>
          {materialId
            ? 'Click "Generate 7-Day Plan" to create a personalized study schedule.'
            : "Please upload or select a study material first."}
        </div>
      ) : (
        <>
          <div className="card">
            <div className="card-title">
              <CalendarDays size={18} /> Plan Overview
            </div>
            <p style={{ marginBottom: "0.5rem" }}>{active.overview}</p>
            {active.weak_topics_targeted?.length > 0 && (
              <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap", marginTop: "0.5rem" }}>
                <span style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                  Prioritized Weak Topics:
                </span>
                {active.weak_topics_targeted.map((t) => (
                  <span key={t} className="badge badge-warning">
                    {t}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="grid-2">
            {active.days?.map((day) => (
              <div key={day.day} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.6rem" }}>
                  <strong>
                    Day {day.day}: {day.title}
                  </strong>
                  <span className="badge">
                    <Clock size={13} /> {day.estimated_minutes} min
                  </span>
                </div>
                <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", marginBottom: "0.65rem" }}>
                  {day.focus_topics?.map((ft, idx) => (
                    <span key={idx} className="badge badge-success">
                      {ft}
                    </span>
                  ))}
                </div>
                <ul style={{ paddingLeft: "1.2rem", fontSize: "0.9rem", display: "flex", flexDirection: "column", gap: "0.35rem" }}>
                  {day.tasks?.map((task, idx) => (
                    <li key={idx}>{task}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
