import { useEffect, useState } from "react";
import {
  BarChart3,
  BookOpen,
  CalendarDays,
  CheckCircle2,
  FileUp,
  HelpCircle,
  Layers,
  Palette,
  Sparkles,
} from "lucide-react";

const THEMES = [
  { id: "genai", label: "GenAI Hologram (HUD)" },
  { id: "emerald", label: "Emerald (Dark)" },
  { id: "violet", label: "Royal Violet (Dark)" },
  { id: "indigo", label: "Midnight Indigo (Dark)" },
  { id: "light", label: "Daylight (Light)" },
];

const NAV_ITEMS = [
  { id: "upload", label: "Upload Material", icon: FileUp },
  { id: "summary", label: "AI Summary", icon: BookOpen },
  { id: "flashcards", label: "Flashcards", icon: Layers },
  { id: "quiz", label: "Quizzes", icon: HelpCircle },
  { id: "schedule", label: "Study Schedule", icon: CalendarDays },
  { id: "analytics", label: "Analytics", icon: BarChart3 },
];

export default function Layout({
  activeTab,
  onTabChange,
  health,
  children,
  topbarRight,
}) {
  const [theme, setTheme] = useState(
    () => localStorage.getItem("studyai_theme") || "genai"
  );

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("studyai_theme", theme);
  }, [theme]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Sparkles size={20} />
          </div>
          <div>
            <h1>StudyAI</h1>
            <span>AI Learning Platform</span>
          </div>
        </div>

        <nav className="nav-list">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                className={`nav-btn ${activeTab === item.id ? "active" : ""}`}
                onClick={() => onTabChange(item.id)}
              >
                <Icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: "0.75rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
          <div>
            <label
              htmlFor="theme-select"
              style={{ display: "flex", alignItems: "center", gap: "0.4rem", marginBottom: "0.35rem", fontWeight: 600 }}
            >
              <Palette size={14} /> Theme
            </label>
            <select
              id="theme-select"
              className="select"
              value={theme}
              onChange={(e) => setTheme(e.target.value)}
            >
              {THEMES.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          {health ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.35rem" }}>
              <span className="badge badge-success">
                <CheckCircle2 size={13} /> API Online ({health.storage_mode})
              </span>
              <span>Model: {health.model}</span>
            </div>
          ) : (
            <span className="badge badge-danger">Backend Offline</span>
          )}
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <h2 style={{ fontSize: "1.1rem", fontWeight: 600 }}>
            {NAV_ITEMS.find((n) => n.id === activeTab)?.label}
          </h2>
          <div>{topbarRight}</div>
        </header>
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
