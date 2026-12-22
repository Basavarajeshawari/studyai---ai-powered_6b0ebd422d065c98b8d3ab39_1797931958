import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Sparkles } from "lucide-react";
import { fetchFlashcards, generateFlashcards } from "../api/client";
import FlashcardCard from "../components/FlashcardCard";

export default function FlashcardsPage({ materialId }) {
  const [sets, setSets] = useState([]);
  const [count, setCount] = useState(8);
  const [index, setIndex] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!materialId) return;
    setIndex(0);
    fetchFlashcards(materialId)
      .then(setSets)
      .catch(() => setSets([]));
  }, [materialId]);

  const handleGenerate = async () => {
    if (!materialId) return;
    setLoading(true);
    setError("");
    try {
      const created = await generateFlashcards(materialId, count);
      setSets((prev) => [created, ...prev]);
      setIndex(0);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to generate flashcards.");
    } finally {
      setLoading(false);
    }
  };

  const cards = sets[0]?.flashcards || [];
  const currentCard = cards[index];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h3 style={{ fontSize: "1.05rem" }}>Interactive Flashcards</h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            Click any card to flip between question and answer.
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          <select
            className="select"
            style={{ width: "auto" }}
            value={count}
            onChange={(e) => setCount(Number(e.target.value))}
          >
            <option value={5}>5 Cards</option>
            <option value={8}>8 Cards</option>
            <option value={12}>12 Cards</option>
          </select>
          <button className="btn btn-primary" onClick={handleGenerate} disabled={!materialId || loading}>
            <Sparkles size={16} />
            {loading ? "Generating..." : "Generate Flashcards"}
          </button>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {!cards.length ? (
        <div className="card" style={{ color: "var(--text-muted)" }}>
          {materialId
            ? 'Click "Generate Flashcards" to build an interactive deck.'
            : "Please upload or select a study material first."}
        </div>
      ) : (
        <>
          <FlashcardCard key={currentCard.id || index} card={currentCard} />

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <button
              className="btn btn-secondary"
              disabled={index === 0}
              onClick={() => setIndex((i) => Math.max(0, i - 1))}
            >
              <ChevronLeft size={16} /> Previous
            </button>
            <span style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
              Card {index + 1} of {cards.length}
            </span>
            <button
              className="btn btn-secondary"
              disabled={index >= cards.length - 1}
              onClick={() => setIndex((i) => Math.min(cards.length - 1, i + 1))}
            >
              Next <ChevronRight size={16} />
            </button>
          </div>
        </>
      )}
    </div>
  );
}
