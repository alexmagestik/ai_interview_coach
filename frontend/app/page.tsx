"use client";

import { useEffect, useMemo, useRef, useState } from "react";

type Mode = "vacancy_analysis" | "questions" | "answer_practice" | "self_presentation";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

const MODE_LABELS: Record<Mode, string> = {
  vacancy_analysis: "Анализ вакансии",
  questions: "Генерация вопросов",
  answer_practice: "Проработка ответа",
  self_presentation: "Самопрезентация"
};

const MODE_PLACEHOLDERS: Record<Mode, string> = {
  vacancy_analysis: "Вставьте текст вакансии или ссылку и укажите, что разобрать.",
  questions: "Напишите роль и попросите сгенерировать вопросы (например, 10 вопросов).",
  answer_practice: "Вставьте ваш черновик ответа, чтобы улучшить его по STAR.",
  self_presentation: "Опишите ваш опыт, чтобы собрать самопрезентацию на 60-90 секунд."
};

const PROFESSION_OPTIONS = [
  "Backend Python",
  "Product Manager",
  "Designer",
  "Frontend React",
  "Data Analyst",
  "QA Engineer",
  "HR Recruiter"
];

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function HomePage() {
  const [mode, setMode] = useState<Mode>("vacancy_analysis");
  const [profession, setProfession] = useState("Backend Python");
  const [sessionId, setSessionId] = useState<string>("");
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const checklist = useMemo(
    () => [
      "Резюме и краткий питч на 60 секунд",
      "3-5 вопросов работодателю",
      "2 STAR-кейса по ключевым компетенциям",
      "Проверка техники и тайминга интервью"
    ],
    []
  );

  const createSession = async () => {
    const res = await fetch(`${API_URL}/api/sessions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode })
    });
    if (!res.ok) {
      throw new Error("Не удалось создать сессию");
    }
    const data = await res.json();
    setSessionId(data.session_id);
    setMessages([]);
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim()) return;
    setError("");
    setLoading(true);
    try {
      let currentSessionId = sessionId;
      if (!currentSessionId) {
        const res = await fetch(`${API_URL}/api/sessions`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mode })
        });
        const data = await res.json();
        currentSessionId = data.session_id;
        setSessionId(currentSessionId);
      }

      const userMessage = input.trim();
      setMessages((prev) => [...prev, { role: "user", content: userMessage }]);
      setInput("");

      const res = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: currentSessionId,
          mode,
          profession,
          message: userMessage
        })
      });
      if (!res.ok) {
        throw new Error("Ошибка при запросе к ассистенту");
      }
      const data = await res.json();
      setMessages((prev) => [...prev, { role: "assistant", content: data.answer }]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Неизвестная ошибка");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="page">
      <section className="header">
        <h1>AI Interview Coach</h1>
        <button onClick={createSession}>Новая сессия</button>
      </section>

      <section className="panel" style={{ marginBottom: 16 }}>
        <div className="modeButtons">
          {Object.entries(MODE_LABELS).map(([value, label]) => (
            <button
              key={value}
              type="button"
              className={`modeButton ${mode === value ? "active" : ""}`}
              onClick={() => setMode(value as Mode)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="controls">
          <input
            list="profession-options"
            value={profession}
            onChange={(e) => setProfession(e.target.value)}
            placeholder="Профессия / роль (выберите или введите вручную)"
          />
          <datalist id="profession-options">
            {PROFESSION_OPTIONS.map((option) => (
              <option key={option} value={option} />
            ))}
          </datalist>
        </div>
      </section>

      <section className="grid">
        <div className="panel">
          <div className="messages">
            {messages.map((m, i) => (
              <div key={i} className={`message ${m.role}`}>
                {m.content}
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                e.preventDefault();
                if (!loading) {
                  void sendMessage();
                }
              }
            }}
            placeholder={MODE_PLACEHOLDERS[mode]}
          />
          <div className="controls">
            <button onClick={sendMessage} disabled={loading}>
              {loading ? "Отправка..." : "Отправить"}
            </button>
          </div>
          {error ? <p style={{ color: "#b91c1c" }}>{error}</p> : null}
        </div>

        <aside className="panel">
          <h3>Чек-лист подготовки</h3>
          <ul>
            {checklist.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </aside>
      </section>
    </main>
  );
}
