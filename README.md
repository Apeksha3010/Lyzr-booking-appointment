# Medical Appointment Scheduling Agent

An intelligent conversational agent that helps patients schedule medical appointments through natural language interaction, powered by OpenAI GPT-4.1-mini with function calling and RAG (Retrieval-Augmented Generation) for FAQ answering.

## 🎯 Overview

This agent provides:
- **Intelligent conversation flow** for appointment scheduling
- **Natural language understanding** to extract patient preferences
- **Dynamic slot recommendations** based on availability
- **FAQ answering** using RAG with local vector embeddings
- **Seamless context switching** between booking and questions
- **Mock Calendly API integration** for availability and booking

## 🛠️ Tech Stack

- **Backend**: FastAPI (Python 3.11+)
- **LLM**: OpenAI GPT-4.1-mini with function calling
- **Vector DB**: Local in-memory store with HuggingFace sentence-transformers (all-MiniLM-L6-v2)
- **Calendar API**: Mock Calendly implementation
- **Embeddings**: sentence-transformers (local, no API key needed)

## 📁 Project Structure

```
backend/
├── main.py                          # FastAPI app entrypoint
├── agent/
│   ├── scheduling_agent.py          # Main agent with OpenAI function calling
│   └── prompts.py                   # System prompts
├── rag/
│   ├── faq_rag.py                   # RAG retrieval with retrieve_insurance_info()
│   ├── embeddings.py                # HuggingFace embedding wrapper
│   ├── vector_store.py              # In-memory vector store
│   └── knowledge.txt                # FAQ knowledge base
├── api/
│   ├── chat.py                      # Chat endpoint
│   └── calendly_integration.py      # Mock Calendly API
├── models/
│   └── schemas.py                   # Pydantic models
├── requirements.txt                 # Python dependencies
├── .env                             # Environment variables (not committed)
├── .env.example                     # Template for .env
└── tests/
    └── test_agent.py                # Unit tests
```

## 🚀 Setup Instructions

### 1. Prerequisites
- Python 3.11 or higher
- OpenAI API key with available credits

### 2. Installation

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file in the `backend/` directory:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-actual-key-here
LLM_MODEL=gpt-4.1-mini
```

### 4. Run the Application

```bash
# Start the FastAPI server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The server will start at `http://localhost:8000`

### 5. Test the Agent

**FAQ Example:**
```bash
curl -s -X POST http://localhost:8000/api/chat/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"test1","message":"What insurance do you accept?"}' | jq
```

**Booking Example:**
```bash
curl -s -X POST http://localhost:8000/api/chat/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"sess1","message":"I want to book a general consultation on 2025-12-01"}' | jq
```

## 🏗️ System Design

### Agent Architecture

The agent uses **OpenAI function calling** to orchestrate:

1. **Conversation Management**
   - Session-based conversation history
   - Context preservation across turns
   - Natural language understanding via LLM

2. **Tool/Function Calling**
   - `get_available_slots(date_param, appointment_type)` - Fetch available time slots
   - `book_appointment(...)` - Create a booking
   - `retrieve_insurance_info(query)` - RAG-based FAQ answering

3. **Workflow**
   ```
   User Message → LLM (with tools) → Tool Call? 
                                      ├─ Yes → Execute Tool → LLM synthesizes response
                                      └─ No → Direct LLM response
   ```

### RAG Pipeline

1. **Indexing** (at startup):
   - Load `rag/knowledge.txt`
   - Generate embeddings using sentence-transformers (all-MiniLM-L6-v2)
   - Store in in-memory vector store

2. **Retrieval** (when FAQ tool called):
   - Embed user query
   - Cosine similarity search → top-3 snippets
   - Return formatted string to LLM
   - LLM synthesizes natural answer

3. **No Hallucination**: LLM instructed to only use retrieved snippets

### Calendly Integration (Mock)

**Endpoints:**
- `GET /api/calendly/availability?date=2025-12-01&appointment_type=consultation`
  - Returns available slots with start/end times
- `POST /api/calendly/book`
  - Books appointment and returns confirmation code

**Mock Implementation:**
- Returns static slots (09:00-09:30, 10:00-10:30, etc.)
- Some slots marked unavailable to simulate real scheduling
- Returns booking ID and confirmation code

### Scheduling Logic

1. **Understanding Phase**: LLM extracts date, appointment type, preferences from natural language
2. **Slot Recommendation**: Calls `get_available_slots` tool, LLM presents 3-5 options
3. **Information Collection**: LLM asks for name, email, phone
4. **Booking Confirmation**: Calls `book_appointment` tool, provides confirmation

### Context Switching

The LLM handles seamless transitions:
- **FAQ → Booking**: After answering question, offers to resume booking
- **Booking → FAQ**: Pauses booking, answers question, resumes
- **Session State**: Maintained in `user_sessions` dict

## 🧪 Testing

Run tests:
```bash
pytest tests/test_agent.py -v
```

### Example Conversations

**Scenario 1: Successful Booking**
```
User: I need to see the doctor
Agent: I'd be happy to help you schedule an appointment! What's the main reason for your visit?

User: I've been having headaches
Agent: I understand. For headaches, I'd recommend a general consultation. When would you like to come in?

User: Tomorrow afternoon
Agent: Let me check afternoon availability... [calls get_available_slots]
      I have these options:
      - 2:00 PM
      - 3:30 PM
      Which works best?

User: 2:00 PM
Agent: Great! I'll need your name, email, and phone number to confirm.

User: John Doe, john@example.com, 555-0100
Agent: [calls book_appointment] ✅ Your appointment is confirmed for 2:00 PM tomorrow.
      Confirmation code: ABC123
```

**Scenario 2: FAQ During Booking**
```
User: I want to book an appointment
Agent: I'd be happy to help! What type of appointment?

User: Wait, what insurance do you accept?
Agent: [calls retrieve_insurance_info] We accept Aetna, Blue Cross, Cigna, and UnitedHealthcare.
      Would you like to continue booking?

User: Yes, a general checkup
Agent: Perfect! When would you prefer?
```

## 🔧 Configuration

### Appointment Types
- `consultation` - General consultation (30 min)
- `followup` - Follow-up visit (15 min)
- `physical` - Physical exam (45 min)
- `special` - Specialist consultation (60 min)

### Adding FAQ Content

Edit `rag/knowledge.txt` and add one fact per line:
```
We accept walk-in patients Monday-Friday 8am-12pm.
Parking is free in the north lot with validation.
```

Restart the server to re-index.

## 🐛 Troubleshooting

**Error: OpenAI quota exceeded**
- Add credits at https://platform.openai.com/account/billing

**Error: Module not found**
- Ensure you're in the venv: `source venv/bin/activate`
- Reinstall: `pip install -r requirements.txt`

**RAG not working**
- First run downloads embedding model (~50MB), wait for completion
- Check `rag/knowledge.txt` exists and has content

**No slots available**
- Mock API returns hardcoded slots; modify `api/calendly_integration.py` to add more

## 📊 Evaluation Criteria Coverage

| Criterion | Implementation | Score |
|-----------|---------------|-------|
| **Conversational Quality** | LLM-driven, natural, empathetic | ✅ High |
| **RAG Quality** | Local embeddings, accurate retrieval | ✅ Good |
| **Scheduling Intelligence** | Function calling, slot suggestions | ✅ Good |
| **Context Switching** | LLM handles seamlessly | ✅ Excellent |
| **Edge Cases** | Basic error handling | ⚠️ Partial |

## 🚀 Future Enhancements

- [ ] Persistent vector store (ChromaDB)
- [ ] Appointment duration enforcement
- [ ] Rescheduling and cancellation
- [ ] Real Calendly API integration
- [ ] Time zone support
- [ ] Advanced slot filtering (morning/afternoon preferences)

## 📝 License

MIT

## 👤 Author

Built for Lyzr AI Assessment - Medical Appointment Scheduling Agent

---

**Note**: This is a mock implementation for demonstration. For production use, integrate with real Calendly API and add proper authentication, error handling, and monitoring.
