import { useEffect, useState } from "react";
import { CheckCircle2, Sparkles, XCircle } from "lucide-react";
import { fetchQuizzes, generateQuiz, submitQuiz } from "../api/client";

export default function QuizPage({ materialId }) {
  const [questionType, setQuestionType] = useState("MCQ");
  const [numQuestions, setNumQuestions] = useState(5);
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [attempt, setAttempt] = useState(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!materialId) return;
    setAttempt(null);
    setAnswers({});
    fetchQuizzes(materialId)
      .then((list) => setQuiz(list[0] || null))
      .catch(() => setQuiz(null));
  }, [materialId]);

  const handleGenerate = async () => {
    if (!materialId) return;
    setLoading(true);
    setError("");
    setAttempt(null);
    setAnswers({});
    try {
      const created = await generateQuiz(materialId, questionType, numQuestions);
      setQuiz(created);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to generate quiz.");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!quiz) return;
    setSubmitting(true);
    setError("");
    try {
      const res = await submitQuiz(quiz.id, answers);
      setAttempt(res);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to submit quiz.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h3 style={{ fontSize: "1.05rem" }}>AI Quiz & Assessment</h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            Generate MCQ, True/False, or Short Answer quizzes and detect weak topics.
          </p>
        </div>

        <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", alignItems: "center" }}>
          <select
            className="select"
            style={{ width: "auto" }}
            value={questionType}
            onChange={(e) => setQuestionType(e.target.value)}
          >
            <option value="MCQ">MCQ</option>
            <option value="True/False">True/False</option>
            <option value="Short Answer">Short Answer</option>
          </select>

          <select
            className="select"
            style={{ width: "auto" }}
            value={numQuestions}
            onChange={(e) => setNumQuestions(Number(e.target.value))}
          >
            <option value={3}>3 Questions</option>
            <option value={5}>5 Questions</option>
            <option value={8}>8 Questions</option>
            <option value={10}>10 Questions</option>
          </select>

          <button className="btn btn-primary" onClick={handleGenerate} disabled={!materialId || loading}>
            <Sparkles size={16} />
            {loading ? "Generating Quiz..." : "Generate Quiz"}
          </button>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {attempt && (
        <div className="card" style={{ borderColor: "var(--primary)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem", marginBottom: "1rem" }}>
            <div>
              <h3 style={{ fontSize: "1.2rem" }}>
                Score: {attempt.correct_count} / {attempt.total_questions} ({attempt.score_percent}%)
              </h3>
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                Weak Topics:{" "}
                {attempt.weak_topics?.length
                  ? attempt.weak_topics.join(", ")
                  : "None! Great mastery."}
              </p>
            </div>
            <span className={`badge ${attempt.score_percent >= 70 ? "badge-success" : "badge-warning"}`}>
              {attempt.score_percent >= 70 ? "Passed" : "Needs Review"}
            </span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
            {attempt.results?.map((r, i) => (
              <div key={r.question_id} className="card" style={{ background: "var(--surface-elevated)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.35rem" }}>
                  <strong>
                    {i + 1}. {r.question}
                  </strong>
                  {r.is_correct ? (
                    <span className="badge badge-success">
                      <CheckCircle2 size={13} /> Correct
                    </span>
                  ) : (
                    <span className="badge badge-danger">
                      <XCircle size={13} /> Incorrect
                    </span>
                  )}
                </div>
                <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                  Your answer: <strong>{r.user_answer || "(blank)"}</strong> | Correct answer:{" "}
                  <strong style={{ color: "var(--success)" }}>{r.correct_answer}</strong>
                </p>
                <p style={{ fontSize: "0.85rem", marginTop: "0.4rem" }}>{r.explanation}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {quiz && !attempt && (
        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {quiz.questions?.map((q, idx) => (
            <div key={q.id} className="card">
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.65rem" }}>
                <strong>
                  {idx + 1}. {q.question}
                </strong>
                <span className="badge">{q.topic}</span>
              </div>

              {q.question_type === "Short Answer" ? (
                <input
                  className="input"
                  placeholder="Type your concise answer..."
                  value={answers[q.id] || ""}
                  onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                />
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.45rem" }}>
                  {q.options?.map((opt) => (
                    <label
                      key={opt}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "0.6rem",
                        padding: "0.55rem 0.75rem",
                        borderRadius: "8px",
                        background:
                          answers[q.id] === opt ? "rgba(99, 102, 241, 0.18)" : "var(--bg)",
                        border: "1px solid var(--border)",
                        cursor: "pointer",
                      }}
                    >
                      <input
                        type="radio"
                        name={q.id}
                        value={opt}
                        checked={answers[q.id] === opt}
                        onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                      />
                      <span>{opt}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>
          ))}

          <div>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Evaluating..." : "Submit Quiz"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
