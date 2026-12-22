# AI Job Applier - Quick Start Guide ⚡

Get up and running in 5 minutes!

## 📋 Prerequisites

- Python 3.11+ installed
- API key from one of:
  - **Groq** (recommended - fast & affordable) → https://console.groq.com/
  - OpenAI → https://platform.openai.com/
  - Anthropic → https://console.anthropic.com/
  - Google → https://makersuite.google.com/
- Gmail account

## 🚀 Installation (5 steps)

### 1. Clone & Setup Virtual Environment
```bash
cd applyer
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
```

Edit `.env` and set:
```bash
# Required: LLM Provider (Groq recommended for speed!)
LLM_PROVIDER=groq
GROQ_API_KEY=gsk-your-groq-key-here

# Alternative providers:
# LLM_PROVIDER=openai
# OPENAI_API_KEY=sk-...
# 
# LLM_PROVIDER=anthropic
# ANTHROPIC_API_KEY=sk-ant-...
#
# LLM_PROVIDER=google
# GOOGLE_API_KEY=...

# Required: Email (use App Password!)
SMTP_USERNAME=your-email@gmail.com
SMTP_APP_PASSWORD=your-16-char-app-password
FROM_EMAIL=your-email@gmail.com
FROM_NAME="Your Name"

# Safety (keep these for testing)
DRY_RUN=true
AUTO_SEND=false
```

### 3. Get Gmail App Password

🔐 **NEVER use your real Gmail password!**

1. Go to: https://myaccount.google.com/security
2. Enable **2-Step Verification**
3. Go to **App passwords** (search for it)
4. Select **Mail** → Generate
5. Copy the 16-character password to `.env`

### 4. Start Server
```bash
uvicorn app.main:app --reload
```

✅ **Server running at: http://localhost:8000**

### 5. Open Docs
Visit: http://localhost:8000/docs

## 🎯 First Application (3 API calls)

### 1. Upload Resume
```bash
curl -X POST http://localhost:8000/profile/resume \
  -F "file=@your-resume.pdf"
```

### 2. Submit Job
```bash
curl -X POST http://localhost:8000/apply/text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Senior Software Engineer at Acme Corp. Requirements: Python, React, AWS. Apply to jobs@acme.com with REQ-2024 in subject."
  }'
```

**Save the `thread_id` from response!**

### 3. Check Status & Approve
```bash
# Check status
curl http://localhost:8000/apply/YOUR_THREAD_ID

# Approve
curl -X POST http://localhost:8000/apply/YOUR_THREAD_ID/approve \
  -H "Content-Type: application/json" \
  -d '{"action": "approve"}'
```

## 📧 What Happens?

1. ✅ **Extracts** job info (title, company, email, requirements)
2. ✅ **Matches** your profile to job requirements
3. ✅ **Generates** personalized email
4. ✅ **Corrects** grammar, tone, and checks for fabrications
5. ✅ **Evaluates** quality across 6 dimensions
6. ⏸️ **Pauses** for your approval
7. ✅ **Sends** email (in DRY_RUN mode: just logs)

## 🧪 Test Mode

With `DRY_RUN=true` (default):
- ✅ All agents run normally
- ✅ Emails are generated and evaluated
- ✅ Workflow completes fully
- ❌ **No actual emails sent** (just logged)

Perfect for testing!

## 🚨 Going Live (Send Real Emails)

**Only after testing thoroughly:**

1. Set `DRY_RUN=false` in `.env`
2. Keep `AUTO_SEND=false` (require approval)
3. Restart server
4. Review EVERY email before approving

## 🐳 Docker Quick Start

```bash
# 1. Configure .env
cp .env.example .env
# Edit .env

# 2. Start
docker-compose up -d

# 3. View logs
docker-compose logs -f app

# 4. Access API
# http://localhost:8000
```

## ❓ Troubleshooting

### "No profile found"
→ Upload resume first: `POST /profile/resume`

### "LLM configuration invalid"
→ Check API key in `.env` for your chosen provider:
- Groq: `GROQ_API_KEY=gsk-...`
- OpenAI: `OPENAI_API_KEY=sk-...`
- Anthropic: `ANTHROPIC_API_KEY=sk-ant-...`
- Google: `GOOGLE_API_KEY=...`

### "Email configuration invalid"
→ Use Gmail App Password (16 chars), not real password

### "SMTP authentication failed"
→ Enable 2-Step Verification, then create App Password

### Tests failing
→ Run: `pytest -v` to see specific failures

## 📚 Learn More

- **Full docs**: See `README.md`
- **API reference**: http://localhost:8000/docs
- **Workflow diagram**: See `README.md` Mermaid chart
- **Configuration**: See `.env.example` with comments

## 🎓 Next Steps

1. ✅ Test with DRY_RUN=true
2. ✅ Review generated emails
3. ✅ Adjust prompts in `app/prompts/` if needed
4. ✅ Tune settings (iteration count, evaluation threshold)
5. ✅ Set DRY_RUN=false when ready

## 💡 Pro Tips

- **Customize prompts**: Edit `app/prompts/*.md` files
- **Monitor logs**: Check `logs/applyer.log`
- **View history**: `GET /apply` to see all applications
- **Edit emails**: Use `action: "edit"` to modify before sending
- **Multiple LLMs**: Switch between OpenAI/Anthropic/Google/Groq anytime
- **Try Groq**: Ultra-fast inference with open models (10-100x faster!)

---

**Questions? Check the full README.md or open an issue!**

**Happy job hunting! 🚀**
