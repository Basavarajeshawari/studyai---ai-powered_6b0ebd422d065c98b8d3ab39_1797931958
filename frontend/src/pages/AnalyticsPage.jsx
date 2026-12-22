import { useEffect, useState } from "react";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from "chart.js";
import { Bar, Line } from "react-chartjs-2";
import { fetchAnalytics } from "../api/client";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend
);

const CHART_OPTIONS = {
  responsive: true,
  plugins: {
    legend: { labels: { color: "#cbd5e1" } },
  },
  scales: {
    x: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.1)" } },
    y: {
      beginAtZero: true,
      ticks: { color: "#94a3b8" },
      grid: { color: "rgba(148,163,184,0.1)" },
    },
  },
};

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchAnalytics()
      .then(setData)
      .catch(() => setError("Could not load analytics from backend."));
  }, []);

  if (error) return <div className="alert-error">{error}</div>;
  if (!data) return <div className="card">Loading analytics...</div>;

  const trendLabels = data.score_trend.map((_, idx) => `Quiz ${idx + 1}`);
  const trendData = {
    labels: trendLabels,
    datasets: [
      {
        label: "Score (%)",
        data: data.score_trend.map((item) => item.score_percent),
        borderColor: "#6366f1",
        backgroundColor: "rgba(99, 102, 241, 0.3)",
        tension: 0.3,
      },
    ],
  };

  const weakData = {
    labels: data.weak_topics.map((w) => w.topic),
    datasets: [
      {
        label: "Weak Topic Occurrences",
        data: data.weak_topics.map((w) => w.occurrences),
        backgroundColor: "rgba(245, 158, 11, 0.65)",
        borderColor: "#f59e0b",
        borderWidth: 1,
      },
    ],
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="grid-4">
        <div className="card">
          <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Materials Uploaded</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{data.total_materials}</div>
        </div>
        <div className="card">
          <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Quizzes Taken</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{data.total_quizzes_taken}</div>
        </div>
        <div className="card">
          <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Average Score</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, color: "var(--accent)" }}>
            {data.average_score}%
          </div>
        </div>
        <div className="card">
          <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Weak Topics Flagged</div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, color: "var(--warning)" }}>
            {data.weak_topics.length}
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Score Trends</div>
          {data.score_trend.length ? (
            <Line data={trendData} options={CHART_OPTIONS} />
          ) : (
            <p style={{ color: "var(--text-muted)" }}>Complete a quiz to view score trends.</p>
          )}
        </div>

        <div className="card">
          <div className="card-title">Learning Gaps (Weak Topics)</div>
          {data.weak_topics.length ? (
            <Bar data={weakData} options={CHART_OPTIONS} />
          ) : (
            <p style={{ color: "var(--text-muted)" }}>No weak topics recorded yet.</p>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-title">Quiz History</div>
        {!data.quiz_history.length ? (
          <p style={{ color: "var(--text-muted)" }}>No quiz attempts yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Material</th>
                  <th>Type</th>
                  <th>Score</th>
                  <th>Weak Topics</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {data.quiz_history.map((att) => (
                  <tr key={att.id}>
                    <td>{att.material_title || "Study Material"}</td>
                    <td>{att.question_type}</td>
                    <td>
                      <span className={`badge ${att.score_percent >= 70 ? "badge-success" : "badge-warning"}`}>
                        {att.correct_count}/{att.total_questions} ({att.score_percent}%)
                      </span>
                    </td>
                    <td>{att.weak_topics?.length ? att.weak_topics.join(", ") : "None"}</td>
                    <td style={{ color: "var(--text-muted)" }}>
                      {att.created_at ? new Date(att.created_at).toLocaleString() : "-"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
