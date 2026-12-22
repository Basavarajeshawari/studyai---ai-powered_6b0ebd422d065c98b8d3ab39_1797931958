import { useState } from "react";
import { RotateCw } from "lucide-react";

const DIFFICULTY_CLASS = {
  easy: "badge-success",
  medium: "badge-warning",
  hard: "badge-danger",
};

export default function FlashcardCard({ card }) {
  const [flipped, setFlipped] = useState(false);

  return (
    <div
      className="flashcard-box"
      onClick={() => setFlipped((prev) => !prev)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") setFlipped((prev) => !prev);
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
        <span className="badge">{card.topic}</span>
        <span className={`badge ${DIFFICULTY_CLASS[card.difficulty] || ""}`}>
          {card.difficulty}
        </span>
      </div>

      <div style={{ margin: "1.5rem 0", textAlign: "center" }}>
        <div
          style={{
            fontSize: "0.75rem",
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            color: "var(--accent)",
            marginBottom: "0.5rem",
          }}
        >
          {flipped ? "Answer" : "Question"}
        </div>
        <p style={{ fontSize: "1.15rem", fontWeight: 500 }}>
          {flipped ? card.answer : card.question}
        </p>
      </div>

      <div
        style={{
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          gap: "0.4rem",
          fontSize: "0.8rem",
          color: "var(--text-muted)",
        }}
      >
        <RotateCw size={14} /> Click card to flip
      </div>
    </div>
  );
}
