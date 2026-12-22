import { useEffect, useState } from "react";
import { fetchMaterials, healthCheck } from "./api/client";
import Layout from "./components/Layout";
import MaterialSelector from "./components/MaterialSelector";
import AnalyticsPage from "./pages/AnalyticsPage";
import FlashcardsPage from "./pages/FlashcardsPage";
import QuizPage from "./pages/QuizPage";
import SchedulePage from "./pages/SchedulePage";
import SummaryPage from "./pages/SummaryPage";
import UploadPage from "./pages/UploadPage";

export default function App() {
  const [activeTab, setActiveTab] = useState("upload");
  const [materials, setMaterials] = useState([]);
  const [selectedMaterialId, setSelectedMaterialId] = useState("");
  const [health, setHealth] = useState(null);

  useEffect(() => {
    healthCheck()
      .then(setHealth)
      .catch(() => setHealth(null));

    fetchMaterials()
      .then((list) => {
        setMaterials(list);
        if (list.length) setSelectedMaterialId(list[0].id);
      })
      .catch(() => setMaterials([]));
  }, []);

  const handleUploaded = (created) => {
    setMaterials((prev) => [created, ...prev]);
    setSelectedMaterialId(created.id);
  };

  const handleDeleted = (deletedId) => {
    setMaterials((prev) => {
      const next = prev.filter((m) => m.id !== deletedId);
      if (selectedMaterialId === deletedId) {
        setSelectedMaterialId(next[0]?.id || "");
      }
      return next;
    });
  };

  return (
    <Layout
      activeTab={activeTab}
      onTabChange={setActiveTab}
      health={health}
      topbarRight={
        <MaterialSelector
          materials={materials}
          selectedId={selectedMaterialId}
          onSelect={setSelectedMaterialId}
        />
      }
    >
      {activeTab === "upload" && (
        <UploadPage
          materials={materials}
          onUploaded={handleUploaded}
          onDeleted={handleDeleted}
          onSelectMaterial={(id) => {
            setSelectedMaterialId(id);
            setActiveTab("summary");
          }}
        />
      )}
      {activeTab === "summary" && <SummaryPage materialId={selectedMaterialId} />}
      {activeTab === "flashcards" && <FlashcardsPage materialId={selectedMaterialId} />}
      {activeTab === "quiz" && <QuizPage materialId={selectedMaterialId} />}
      {activeTab === "schedule" && <SchedulePage materialId={selectedMaterialId} />}
      {activeTab === "analytics" && <AnalyticsPage />}
    </Layout>
  );
}
