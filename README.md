# AI Job Applier 🤖📧

**Production-quality, agentic job application automation system** built with FastAPI, LangChain, and LangGraph.

Automatically extracts job information, matches your profile, generates tailored emails, evaluates quality, and sends applications—all with **human-in-the-loop approval** for safety.

## ✨ Features

- **Multi-Agent Architecture**: 5 specialized agents (Extractor, Matcher, Generator, Corrector, Evaluator)
- **Vision Support**: Extract job details from screenshots using vision LLMs
- **LLM Flexibility**: OpenAI, Anthropic (Claude), Google (Gemini), or Groq (fast open models)
- **Quality Control**: 6-dimension evaluation with automatic iteration loops
- **Human-in-the-Loop**: Mandatory approval before sending (safety first!)
- **Safety Features**:
  - 🛡️ Dry-run mode (default: ON)
  - ✋ Human approval required (default: ON)
  - 📊 Rate limiting (default: 20/day)
  - 🔍 Duplicate detection
  - 🚫 Hallucination detection
- **Production-Ready**: Async FastAPI, SQLite persistence, Docker support

---

## 🏗️ Architecture

### Workflow Diagram

```mermaid
graph TB
    Start([User Submits Job Posting]) --> Router[Input Router<br/>Text or Image?]
    
    Router -->|Text| ExtractT[Extractor Agent<br/>LLM with Structured Output]
    Router -->|Image| ExtractI[Extractor Agent<br/>Vision LLM + OCR]
    
    ExtractT --> Validate[Validator<br/>Email, Domain, MX,<br/>Duplicate Check]
    ExtractI --> Validate
    
    Validate -->|Pass| Matcher[Matcher Agent<br/>Profile-Job Fit Analysis]
    Validate -->|Fail| Error[Error Handler<br/>Return Errors]
    
    Matcher --> Generator[Generator Agent<br/>Write Personalized Email]
    
    Generator --> Corrector[Corrector Agent<br/>Grammar, Tone,<br/>Hallucination Check]
    
    Corrector --> Evaluator[Evaluator Agent<br/>LLM-as-Judge<br/>6 Dimensions]
    
    Evaluator -->|Score < Threshold<br/>& Iter < Max| Generator
    Evaluator -->|Score >= Threshold<br/>or Max Iter| Approval[Human Approval<br/>⏸️ LangGraph Interrupt]
    
    Approval -->|Approve| Sender[Email Sender<br/>Rate Limit Check<br/>Attach Resume]
    Approval -->|Edit| Sender
    Approval -->|Reject| Complete[Complete<br/>Mark as Rejected]
    
    Sender --> Logger[Database Logger<br/>Persist Application]
    Logger --> Complete
    
    Error --> Complete
    Complete --> End([End])
    
    style Start fill:#e1f5e1
    style Approval fill:#ffe1e1
    style Sender fill:#e1e5ff
    style Complete fill:#f0f0f0
    style Error fill:#ffcccc
```

### Component Overview

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **API** | FastAPI | REST endpoints, CORS, error handling |
| **Workflow** | LangGraph | State machine with checkpointing |
| **Agents** | LangChain | LLM-powered decision making |
| **Models** | OpenAI/Anthropic/Gemini/Groq | Text generation and vision |
| **Database** | SQLite + SQLAlchemy | Persistence and history |
| **Email** | SMTP / Gmail API | Delivery with retry logic |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- OpenAI, Anthropic, or Google API key
- Gmail account with App Password (or Gmail API credentials)

### Installation

1. **Clone and setup**:
```bash
git clone <repo-url>
cd applyer
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your credentials
```

**Required configuration**:
```bash
# Choose your LLM provider
LLM_PROVIDER=groq  # openai, anthropic, google, or groq

# Provider API key (choose one)
GROQ_API_KEY=gsk-...        # Fast & affordable!
# OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...
# GOOGLE_API_KEY=...

# Gmail SMTP (use App Password, NOT real password!)
SMTP_USERNAME=your-email@gmail.com
SMTP_APP_PASSWORD=your-16-char-app-password
FROM_EMAIL=your-email@gmail.com
FROM_NAME="Your Name"

# Safety (recommended defaults)
DRY_RUN=true        # Test without sending
AUTO_SEND=false     # Require human approval
```

3. **Run the server**:
```bash
uvicorn app.main:app --reload
```

API will be available at: `http://localhost:8000`

Swagger docs: `http://localhost:8000/docs`

---

## 📖 Usage Guide

### Step 1: Upload Your Resume

```bash
curl -X POST http://localhost:8000/profile/resume \
  -F "file=@resume.pdf" \
  -F "email=your-email@example.com"
```

**Response**:
```json
{
  "success": true,
  "profile_id": "your-email@example.com",
  "parsed_profile": {
    "full_name": "John Doe",
    "email": "your-email@example.com",
    "technical_skills": ["Python", "JavaScript", "React", ...],
    "work_experience": [...]
  }
}
```

### Step 2: Submit Job Posting

**Option A: Text**
```bash
curl -X POST http://localhost:8000/apply/text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Senior Software Engineer\nAcme Corp\n\nWe are hiring...\nApply: jobs@acme.com"
  }'
```

**Option B: Image (Screenshot)**
```bash
curl -X POST http://localhost:8000/apply/image \
  -F "file=@job_posting.png"
```

**Response**:
```json
{
  "thread_id": "uuid-here",
  "status": "awaiting_approval",
  "extracted_job": {
    "company": "Acme Corp",
    "job_title": "Senior Software Engineer",
    "hr_emails": ["jobs@acme.com"],
    ...
  }
}
```

### Step 3: Check Status

```bash
curl http://localhost:8000/apply/{thread_id}
```

**Response**:
```json
{
  "thread_id": "...",
  "status": "awaiting_approval",
  "draft_email": {
    "subject": "Application for Senior Software Engineer - REQ-2024 - John Doe",
    "body": "Dear Hiring Manager,\n\nI am writing to express my strong interest..."
  },
  "evaluation": {
    "overall_score": 8.7,
    "verdict": "good",
    "relevance": {"score": 8.5, ...},
    "accuracy": {"score": 10.0, ...}
  },
  "can_approve": true
}
```

### Step 4: Approve, Edit, or Reject

**Approve**:
```bash
curl -X POST http://localhost:8000/apply/{thread_id}/approve \
  -H "Content-Type: application/json" \
  -d '{"action": "approve"}'
```

**Edit then send**:
```bash
curl -X POST http://localhost:8000/apply/{thread_id}/approve \
  -H "Content-Type: application/json" \
  -d '{
    "action": "edit",
    "edited_subject": "Modified subject line",
    "edited_body": "Modified email body..."
  }'
```

**Reject**:
```bash
curl -X POST http://localhost:8000/apply/{thread_id}/approve \
  -H "Content-Type: application/json" \
  -d '{
    "action": "reject",
    "feedback": "Job not a good fit"
  }'
```

### Step 5: View History

```bash
curl http://localhost:8000/apply
```

---

## 🔧 Configuration

### LLM Providers

**OpenAI**:
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview
OPENAI_VISION_MODEL=gpt-4-vision-preview
```

**Anthropic (Claude)**:
```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-3-sonnet-20240229
```

**Google (Gemini)**:
```bash
LLM_PROVIDER=google
GOOGLE_API_KEY=...
GOOGLE_MODEL=gemini-pro
GOOGLE_VISION_MODEL=gemini-pro-vision
```

**Groq (Fast & Affordable!)** ⚡:
```bash
LLM_PROVIDER=groq
GROQ_API_KEY=gsk-...
GROQ_MODEL=mixtral-8x7b-32768
GROQ_VISION_MODEL=llama-3.2-90b-vision-preview
```

**Available Groq Models**:
- `mixtral-8x7b-32768` - Mixtral 8x7B (recommended for quality)
- `llama-3.1-70b-versatile` - Llama 3.1 70B (great balance)
- `llama-3.1-8b-instant` - Llama 3.1 8B (fastest)
- `gemma2-9b-it` - Gemma 2 9B (efficient)
- `llama-3.2-90b-vision-preview` - Vision model for screenshots

**Why Groq?**
- ⚡ **Ultra-fast inference** (10-100x faster than typical providers)
- 💰 **Cost-effective** (often cheaper than OpenAI/Anthropic)
- 🔓 **Open source models** (Llama, Mixtral, Gemma)
- 🚀 **Easy to get started** (free tier available)

Get your Groq API key: https://console.groq.com/

### Gmail App Password Setup

**NEVER use your real Gmail password!** Use an App Password:

1. Enable 2-Step Verification on your Google Account
2. Go to: **Google Account → Security → App passwords**
3. Select **Mail** and generate a password
4. Copy the 16-character password to `.env`:
   ```bash
   SMTP_APP_PASSWORD=abcd efgh ijkl mnop
   ```

### Safety Settings

```bash
# DRY_RUN: Log emails without sending (RECOMMENDED for testing)
DRY_RUN=true

# AUTO_SEND: Skip human approval (DANGEROUS! Keep false)
AUTO_SEND=false

# Rate limit
MAX_EMAILS_PER_DAY=20

# Quality threshold (1-10)
MIN_EVALUATION_SCORE=8.0

# Max correction iterations
MAX_CORRECTION_ITERATIONS=3
```

---

## 🐳 Docker Deployment

### Build and Run

```bash
# Copy and configure .env
cp .env.example .env
# Edit .env with your credentials

# Build and start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Docker Configuration

The `docker-compose.yml` includes:
- Persistent volumes for data, logs, databases
- Health checks
- Auto-restart policy
- Environment variable passthrough

---

## 🧪 Testing

### Run Tests

```bash
# Install test dependencies (included in requirements.txt)
pip install pytest pytest-asyncio pytest-mock

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_extractor.py -v
```

### Test Coverage

- ✅ Extractor agent (text extraction)
- ✅ Email validator (format, domain, MX)
- ✅ Evaluator scoring logic
- ✅ Email sender (dry-run mode)
- ✅ API endpoints (integration tests)

---

## 📊 API Reference

### Profile Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/profile/resume` | POST | Upload PDF resume |
| `/profile` | GET | Get active profile |
| `/profile` | PUT | Update profile fields |

### Application Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/apply/text` | POST | Start workflow with text |
| `/apply/image` | POST | Start workflow with image |
| `/apply/{thread_id}` | GET | Get workflow status |
| `/apply/{thread_id}/approve` | POST | Approve/edit/reject |
| `/apply` | GET | Get application history |

### Health Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Simple health check |
| `/health/detailed` | GET | Detailed component status |

---

## 🛡️ Safety & Best Practices

### Why Human Approval is Mandatory

**AUTO_SEND is disabled by default for critical reasons:**

1. **Spam Risk**: Auto-sending AI emails can flag your account
2. **Accuracy**: Agents may hallucinate or misunderstand requirements
3. **Professionalism**: You should review before representing yourself
4. **Legal**: Some jurisdictions require human oversight for automated communications

### Hallucination Prevention

The system has **4 layers of hallucination detection**:

1. **Matcher Agent**: Only uses facts from profile
2. **Generator Agent**: Receives explicit "NEVER fabricate" instructions
3. **Corrector Agent**: Fact-checks every claim against profile (CRITICAL)
4. **Evaluator Agent**: Scores accuracy with 1.5x weight

If fabrications are detected, the email fails evaluation and requires revision.

### Rate Limiting

Emails are limited to `MAX_EMAILS_PER_DAY` (default: 20) to:
- Prevent spam behavior
- Protect your sender reputation
- Comply with email provider policies

### Duplicate Detection

Before sending, the system checks if you've already applied to:
- Same company + job title + HR email

This prevents embarrassing duplicate applications.

---

## 🏗️ Project Structure

```
applyer/
├── app/
│   ├── main.py                  # FastAPI entry point
│   ├── config.py                # Settings and configuration
│   │
│   ├── api/                     # REST API routes
│   │   ├── routes_profile.py
│   │   ├── routes_apply.py
│   │   └── routes_health.py
│   │
│   ├── schemas/                 # Pydantic models
│   │   ├── job_info.py
│   │   ├── profile.py
│   │   ├── email.py
│   │   ├── evaluation.py
│   │   └── api_models.py
│   │
│   ├── db/                      # Database layer
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── session.py           # DB session management
│   │   └── crud.py              # CRUD operations
│   │
│   ├── tools/                   # LangChain tools
│   │   ├── resume_parser.py
│   │   ├── email_validator.py
│   │   └── email_sender.py
│   │
│   ├── agents/                  # Agent implementations
│   │   ├── extractor.py
│   │   ├── matcher.py
│   │   ├── generator.py
│   │   ├── corrector.py
│   │   └── evaluator.py
│   │
│   ├── prompts/                 # System prompts (editable!)
│   │   ├── extractor_prompt.md
│   │   ├── matcher_prompt.md
│   │   ├── generator_prompt.md
│   │   ├── corrector_prompt.md
│   │   └── evaluator_prompt.md
│   │
│   ├── graph/                   # LangGraph workflow
│   │   ├── state.py             # ApplicationState
│   │   ├── builder.py           # Graph construction
│   │   ├── edges.py             # Routing logic
│   │   └── nodes/               # 10 workflow nodes
│   │
│   └── utils/                   # Utilities
│       ├── llm_factory.py       # LLM provider factory
│       └── logging.py           # Logging setup
│
├── tests/                       # Test suite
│   ├── test_extractor.py
│   ├── test_validator.py
│   ├── test_evaluator.py
│   ├── test_sender.py
│   └── test_api.py
│
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🔮 Future Improvements

### Short-term
- [ ] **Cover letter generation**: Optional formal cover letters
- [ ] **Multiple resume variants**: Different resumes for different roles
- [ ] **Follow-up scheduler**: Auto-schedule follow-up emails
- [ ] **Application analytics**: Success rate tracking and insights

### Medium-term
- [ ] **LinkedIn/Indeed scraping**: Auto-find jobs matching criteria
- [ ] **Interview prep agent**: Generate interview Q&A based on job
- [ ] **Salary negotiation agent**: Draft negotiation emails
- [ ] **Application status tracking**: Track responses and next steps

### Long-term
- [ ] **Streamlit UI**: Web interface for non-technical users
- [ ] **React dashboard**: Full-featured SPA with real-time updates
- [ ] **Multi-user support**: Team/organization features
- [ ] **Advanced analytics**: ML-powered success prediction
- [ ] **Integration marketplace**: Connect to ATS, LinkedIn, etc.

---

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Write tests for new features
4. Ensure all tests pass: `pytest`
5. Submit a pull request

---

## ⚠️ Disclaimer

This tool is for **personal use** only. When using:

- ✅ **DO**: Review all emails before sending
- ✅ **DO**: Keep DRY_RUN=true for testing
- ✅ **DO**: Use responsibly and ethically
- ❌ **DON'T**: Send without human review
- ❌ **DON'T**: Spam companies with applications
- ❌ **DON'T**: Fabricate experience or skills

**You are responsible for the content of emails sent using this system.**

---

## 📄 License

MIT License - see LICENSE file for details

---

## 💬 Support

- **Issues**: Open a GitHub issue
- **Documentation**: See `/docs` endpoint when running
- **Logs**: Check `logs/applyer.log` for debugging

---

## 🙏 Acknowledgments

Built with:
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [LangChain](https://python.langchain.com/) - LLM application framework
- [LangGraph](https://langchain-ai.github.io/langgraph/) - Stateful agent workflows
- [Pydantic](https://docs.pydantic.dev/) - Data validation
- [SQLAlchemy](https://www.sqlalchemy.org/) - Database ORM

---

**Made with ❤️ for job seekers everywhere. Good luck with your applications! 🚀**
