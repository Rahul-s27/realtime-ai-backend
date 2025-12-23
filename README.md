# Realtime AI Backend (WebSockets + Supabase)

A **FastAPI-based backend** for real-time AI-powered conversational sessions using **WebSockets**, **LLM streaming**, and **Supabase (PostgreSQL)** for persistent session storage and post-session AI summarization.

This project focuses on **backend engineering patterns** such as real-time bi-directional communication, async processing, stateful session handling, and AI-driven automation.

---

## 🚀 Project Overview

This backend simulates a real-time conversational AI session where:

- Clients connect via a WebSocket session
- User messages are processed asynchronously
- AI responses are streamed **token-by-token**
- All conversation events are persisted in Supabase
- When the session ends, an **AI-generated summary** is automatically created and stored

The system is intentionally backend-focused and does not emphasize UI/UX.

---

## ✨ Features

- **Real-time WebSocket Communication**
- **Token-by-token AI response streaming**
- **Stateful session management**
- **Detailed event logging**
- **LLM tool / function calling**
- **Automatic post-session summarization**
- **Asynchronous, non-blocking architecture**

---

## 🛠️ Tech Stack

### Backend
- **Python 3.9+**
- **FastAPI**
- **Uvicorn**
- **WebSockets**

### AI / LLM
- Streaming-capable LLM API (OpenAI / Gemini / DeepSeek)

### Database
- **Supabase (PostgreSQL)**

---

## 📁 Project Structure

```
realtime-ai-backend/
├── app/
│   ├── main.py
│   ├── websocket.py
│   ├── llm.py
│   ├── db.py
│   ├── summary.py
│   └── models.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quickstart

### Prerequisites
- Python 3.9+
- Supabase account
- LLM API key

---

## 🔧 Installation

```bash
git clone <your-repo-url>
cd realtime-ai-backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

---

## 🔐 Environment Variables

Create a `.env` file:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_service_role_key
LLM_API_KEY=your_llm_api_key
```

---

## 🗄️ Supabase Database Schema

```sql
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'event_type') THEN
        CREATE TYPE event_type AS ENUM ('user_message', 'ai_message', 'tool_call');
    END IF;
END$$;

CREATE TABLE IF NOT EXISTS public.sessions (
    session_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NULL,
    start_time timestamptz NOT NULL DEFAULT now(),
    end_time timestamptz NULL,
    duration interval GENERATED ALWAYS AS (
        CASE WHEN end_time IS NULL THEN NULL ELSE (end_time - start_time) END
    ) STORED,
    summary text NULL
);

CREATE TABLE IF NOT EXISTS public.events (
    id bigserial PRIMARY KEY,
    session_id uuid NOT NULL REFERENCES public.sessions(session_id) ON DELETE CASCADE,
    event_type event_type NOT NULL,
    content text NOT NULL,
    timestamp timestamptz NOT NULL DEFAULT now()
);
```

---

## 🖥️ Running the Server

```bash
uvicorn app.main:app --reload
```

WebSocket endpoint:

```
ws://localhost:8000/ws/session/{session_id}
```

---

## 🧪 Testing the WebSocket

```javascript
const ws = new WebSocket("ws://localhost:8000/ws/session/test-session-1");
ws.onopen = () => ws.send("Hello AI");
ws.onmessage = (e) => console.log(e.data);
```

---

## 🎯 Design Decisions

- WebSockets for real-time streaming
- Event-based persistence
- Tool calling for complex AI interaction
- Async post-session summarization

---

## 📄 License

MIT
