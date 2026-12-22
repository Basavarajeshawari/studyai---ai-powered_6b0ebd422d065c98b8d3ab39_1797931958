import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  timeout: 60000,
});

export const healthCheck = () => api.get("/health").then((r) => r.data);

export const uploadMaterialFile = (file, title) => {
  const formData = new FormData();
  formData.append("file", file);
  if (title) formData.append("title", title);
  return api
    .post("/materials/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    .then((r) => r.data.material);
};

export const uploadMaterialText = (text, title) =>
  api.post("/materials/upload", { text, title }).then((r) => r.data.material);

export const fetchMaterials = () =>
  api.get("/materials").then((r) => r.data.materials);

export const deleteMaterial = (materialId) =>
  api.delete(`/materials/${materialId}`).then((r) => r.data);

export const generateSummary = (materialId) =>
  api
    .post("/summaries/generate", { material_id: materialId })
    .then((r) => r.data.summary);

export const fetchSummaries = (materialId) =>
  api
    .get("/summaries", { params: materialId ? { material_id: materialId } : {} })
    .then((r) => r.data.summaries);

export const generateFlashcards = (materialId, count = 8) =>
  api
    .post("/flashcards/generate", { material_id: materialId, count })
    .then((r) => r.data.flashcard_set);

export const fetchFlashcards = (materialId) =>
  api
    .get("/flashcards", { params: materialId ? { material_id: materialId } : {} })
    .then((r) => r.data.flashcard_sets);

export const generateQuiz = (materialId, questionType, numQuestions) =>
  api
    .post("/quizzes/generate", {
      material_id: materialId,
      question_type: questionType,
      num_questions: numQuestions,
    })
    .then((r) => r.data.quiz);

export const submitQuiz = (quizId, answers) =>
  api
    .post("/quizzes/submit", { quiz_id: quizId, answers })
    .then((r) => r.data.attempt);

export const fetchQuizzes = (materialId) =>
  api
    .get("/quizzes", { params: materialId ? { material_id: materialId } : {} })
    .then((r) => r.data.quizzes);

export const generateSchedule = (materialId, examDate) =>
  api
    .post("/schedules/generate", {
      material_id: materialId,
      exam_date: examDate || null,
    })
    .then((r) => r.data.schedule);

export const fetchSchedules = (materialId) =>
  api
    .get("/schedules", { params: materialId ? { material_id: materialId } : {} })
    .then((r) => r.data.schedules);

export const fetchAnalytics = (materialId) =>
  api
    .get("/analytics", { params: materialId ? { material_id: materialId } : {} })
    .then((r) => r.data);

export default api;
