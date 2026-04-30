# AI Interview Coach

Веб-приложение для подготовки к собеседованиям.  
Проект реализует LLM + RAG подход: анализирует вакансии, генерирует вопросы, помогает с ответами по STAR и формирует рекомендации по самопрезентации.

Full-stack проект: `Next.js` (frontend) + `FastAPI` (backend) + `OpenAI` + `ChromaDB`.

## Какую проблему решает

- Снижает стресс перед интервью за счет структурированной подготовки.
- Экономит время на поиске типовых вопросов и примеров ответов.
- Помогает формулировать сильные и доказательные ответы на основе личного опыта.
- Стандартизирует подготовку по разным профессиям и форматам интервью.

## Архитектура

Frontend (Next.js) -> Backend (FastAPI) -> RAG (ChromaDB + CSV) -> OpenAI API -> Локальная история сессии

Поток данных:
1. Пользователь выбирает режим и отправляет запрос в чат.
2. Backend делает embedding запроса.
3. RAG извлекает top-k релевантных записей из базы знаний.
4. Формируется prompt: System Prompt + режим + RAG контекст + история + текущий запрос.
5. LLM генерирует ответ и backend сохраняет сообщение в сессию.

## Стек

- Backend: Python 3.11, FastAPI, ChromaDB
- LLM: OpenAI `gpt-4o-mini`
- Embeddings: `text-embedding-3-small`
- Frontend: Next.js 14

## Структура проекта

```text
ai-interview-coach/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── routes/
│   │   │   ├── chat.py
│   │   │   └── sessions.py
│   │   ├── services/
│   │   │   ├── llm_service.py
│   │   │   ├── rag_service.py
│   │   │   └── prompt_builder.py
│   │   └── prompts/
│   │       └── system_prompt.txt
│   ├── data/
│   │   ├── questions.csv
│   │   ├── star_examples.csv
│   │   └── checklists.csv
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── package.json
│   └── tsconfig.json
└── README.md
```

## Режимы ассистента

- Анализ вакансии (`vacancy_analysis`)
- Генерация вопросов (`questions`)
- Проработка ответов (`answer_practice`)
- Самопрезентация (`self_presentation`)

## Локальный запуск

### 1) Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Укажите OPENAI_API_KEY в .env
# При необходимости поменяйте:
# RAG_DATA_DIR=data (разместите в этом каталоге документы для базы знаний)
# CHROMA_PATH=data/chroma
# LOG_LEVEL=INFO (или DEBUG)
uvicorn app.main:app --reload --port 8000
```

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Приложение будет доступно по адресу: `http://localhost:3000`

Если backend работает на нестандартном URL, задайте:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Примеры демо-сценариев

1. **Backend Python**
   - Вставьте текст вакансии в режиме анализа.
   - Переключитесь на генерацию вопросов и попросите 10 вопросов.
   - В режиме проработки ответов запросите 2 STAR-ответа.

2. **Middle Product Manager (финтех)**
   - Попросите поведенческие вопросы.
   - Введите собственный черновик ответа.
   - Получите улучшение по STAR и рекомендации.

## Инструкция по кастомизации под новую профессию

1. Добавьте строки в `backend/data/questions.csv` для новой роли.
2. Добавьте релевантные STAR-кейсы в `backend/data/star_examples.csv`.
3. При необходимости добавьте профильные чек-листы в `backend/data/checklists.csv`.
4. Скорректируйте `backend/app/services/prompt_builder.py` (инструкции режима).
5. Обновите `backend/app/prompts/system_prompt.txt` (роль, стиль, ограничения).
6. Перезапустите backend: индекс RAG пересоберется при старте, если база пустая.

## Ограничения

- В проекте использованы тестовые данные, для реальных данных требуется анонимизация.
- Ассистент не гарантирует получение оффера.
- Ассистент не должен придумывать опыт кандидата.
- Не реализована авторизация, сохранение истории в БД, логирование и мониторинг.
