# AI Job Applier - Project Structure

```
applyer/
├── .env.example                    # Environment variables template
├── .gitignore                      # Git ignore rules
├── requirements.txt                # Python dependencies
├── Dockerfile                      # Container configuration (Stage 7)
├── README.md                       # Main documentation (Stage 7)
├── PROJECT_STRUCTURE.md           # This file
│
├── app/                           # Main application package
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point (Stage 6)
│   ├── config.py                  # Settings and configuration ✓
│   │
│   ├── api/                       # FastAPI routes (Stage 6)
│   │   ├── __init__.py
│   │   ├── routes_profile.py      # Profile/resume endpoints
│   │   ├── routes_apply.py        # Application workflow endpoints
│   │   ├── routes_explore.py      # Shared job board endpoints
│   │   └── routes_health.py       # Health check
│   │
│   ├── schemas/                   # Pydantic models (Stage 2)
│   │   ├── __init__.py
│   │   ├── job_info.py           # Job extraction schemas
│   │   ├── profile.py            # User profile schemas
│   │   ├── email.py              # Email/application schemas
│   │   ├── evaluation.py         # Evaluation/scoring schemas
│   │   └── api_models.py         # API request/response models
│   │
│   ├── db/                        # Database layer (Stage 2)
│   │   ├── __init__.py
│   │   ├── models.py             # SQLAlchemy models
│   │   ├── shared_jobs.py        # Safe shared-job persistence
│   │   ├── session.py            # DB session management
│   │   └── crud.py               # CRUD operations
│   │
│   ├── tools/                     # LangChain tools (Stage 3)
│   │   ├── __init__.py
│   │   ├── resume_parser.py      # PDF resume parsing
│   │   ├── email_validator.py    # Email validation and MX check
│   │   └── email_sender.py       # Email sending tool
│   │
│   ├── agents/                    # Agent implementations (Stage 4)
│   │   ├── __init__.py
│   │   ├── extractor.py          # Job info extraction agent
│   │   ├── matcher.py            # Profile/job matching agent
│   │   ├── generator.py          # Email generation agent
│   │   ├── corrector.py          # Email correction agent
│   │   └── evaluator.py          # Email evaluation agent
│   │
│   ├── prompts/                   # Agent prompts (Stage 4)
│   │   ├── __init__.py
│   │   ├── extractor_prompt.md
│   │   ├── matcher_prompt.md
│   │   ├── generator_prompt.md
│   │   ├── corrector_prompt.md
│   │   └── evaluator_prompt.md
│   │
│   ├── graph/                     # LangGraph workflow (Stage 5)
│   │   ├── __init__.py
│   │   ├── state.py              # ApplicationState definition
│   │   ├── builder.py            # Graph construction
│   │   ├── edges.py              # Conditional routing logic
│   │   └── nodes/                # Graph node implementations
│   │       ├── __init__.py
│   │       ├── input_router.py
│   │       ├── extractor_node.py
│   │       ├── validator_node.py
│   │       ├── matcher_node.py
│   │       ├── generator_node.py
│   │       ├── corrector_node.py
│   │       ├── evaluator_node.py
│   │       ├── approval_node.py
│   │       ├── sender_node.py
│   │       └── logger_node.py
│   │
│   └── utils/                     # Utility modules
│       ├── __init__.py
│       ├── llm_factory.py        # LLM provider factory (Stage 2)
│       └── logging.py            # Logging configuration (Stage 2)
│
├── tests/                         # Test suite (Stage 7)
│   ├── test_explore.py            # Shared job persistence tests
│   ├── __init__.py
│   ├── test_extractor.py
│   ├── test_validator.py
│   ├── test_evaluator.py
│   ├── test_sender.py
│   └── test_api.py
│
├── data/                          # Runtime data (gitignored)
│   └── resumes/                  # Uploaded resume storage
│
├── credentials/                   # Gmail API credentials (gitignored)
│   ├── gmail_credentials.json
│   └── gmail_token.json
│
├── PostgreSQL volume              # Application database (Docker Compose)
└── checkpoints.db                 # LangGraph SQLite checkpoints (gitignored)
```

## Build Stages

### Stage 1: Foundation ✓
- Project structure
- requirements.txt
- .env.example
- config.py
- .gitignore

### Stage 2: Schemas and Database
- Pydantic schemas (job_info, profile, email, evaluation, api_models)
- SQLAlchemy models
- Database session management
- CRUD operations
- LLM factory utility
- Logging utility

### Stage 3: Tools
- Resume parser (pypdf)
- Email validator (regex, DNS/MX check)
- Email sender (SMTP + Gmail API support)

### Stage 4: Agents and Prompts
- Extractor agent (text + vision)
- Matcher agent
- Generator agent
- Corrector agent
- Evaluator agent
- System prompts for each

### Stage 5: LangGraph Workflow
- ApplicationState (TypedDict)
- Graph nodes (10 nodes)
- Conditional edges and routing
- Graph builder with checkpointing

### Stage 6: FastAPI Application
- main.py with CORS and middleware
- Profile routes (upload, view, edit)
- Application routes (text, image, status, approve)
- Health check
- Error handling

### Stage 7: Testing and Documentation
- Unit tests (extractor, validator, evaluator, sender)
- Integration tests
- Dockerfile
- README with Mermaid diagram
- API examples (curl)
- Setup instructions

## Key Design Decisions

1. **Modular Architecture**: Each component is isolated for testability
2. **Type Safety**: Full Pydantic v2 and type hints throughout
3. **Provider Flexibility**: LLM factory supports OpenAI, Anthropic, Google
4. **Safety First**: DRY_RUN and human approval by default
5. **LangGraph StateGraph**: Fully typed state with checkpointing
6. **Async Everything**: FastAPI async endpoints, asyncpg, and aiosqlite for SQLite-backed workflow data
7. **Structured Outputs**: LLM responses are parsed into Pydantic models
8. **Error Handling**: Graceful degradation and clear error states
