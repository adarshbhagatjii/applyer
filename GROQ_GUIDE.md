# Using Groq for Ultra-Fast Job Applications ⚡

Groq provides **blazing-fast inference** with open-source models, making it perfect for the AI Job Applier.

## Why Groq?

- ⚡ **10-100x faster** than typical LLM providers
- 💰 **Cost-effective** - often cheaper than OpenAI/Anthropic
- 🔓 **Open source models** - Llama 3.1, Mixtral, Gemma
- 🆓 **Free tier available** - great for testing
- 🚀 **Easy setup** - same API pattern as other providers

## Quick Setup (3 steps)

### 1. Get Your Groq API Key

1. Visit: https://console.groq.com/
2. Sign up (free!)
3. Go to **API Keys** section
4. Create new key → Copy it

### 2. Configure `.env`

```bash
# LLM Provider
LLM_PROVIDER=groq

# Groq API Key
GROQ_API_KEY=gsk_your_key_here

# Choose your model (optional, defaults to mixtral-8x7b-32768)
GROQ_MODEL=mixtral-8x7b-32768
GROQ_VISION_MODEL=llama-3.2-90b-vision-preview

# (Rest of config - email, safety, etc.)
```

### 3. Run!

```bash
uvicorn app.main:app --reload
```

That's it! The system will now use Groq for all LLM operations.

## Available Models

### Text Models (for email generation, evaluation, etc.)

**Recommended:**
```bash
GROQ_MODEL=mixtral-8x7b-32768
```
- **Best for**: Quality and reasoning
- **Context**: 32K tokens
- **Speed**: Very fast
- **Use case**: Email generation, evaluation

**Fastest:**
```bash
GROQ_MODEL=llama-3.1-8b-instant
```
- **Best for**: Maximum speed
- **Context**: 8K tokens
- **Speed**: Ultra-fast (100+ tokens/sec)
- **Use case**: Quick iterations, testing

**Balanced:**
```bash
GROQ_MODEL=llama-3.1-70b-versatile
```
- **Best for**: Balance of speed and quality
- **Context**: 128K tokens
- **Speed**: Fast
- **Use case**: Complex reasoning

**Efficient:**
```bash
GROQ_MODEL=gemma2-9b-it
```
- **Best for**: Efficiency
- **Context**: 8K tokens
- **Speed**: Very fast
- **Use case**: General tasks

### Vision Models (for job posting screenshots)

```bash
GROQ_VISION_MODEL=llama-3.2-90b-vision-preview
```
- OCR + understanding from images
- Extract job details from screenshots
- Multi-modal capabilities

## Performance Comparison

Typical generation time (200-word email):

| Provider | Time | Notes |
|----------|------|-------|
| **Groq (Mixtral)** | **1-3 sec** | ⚡ Fastest |
| OpenAI GPT-4 | 10-20 sec | High quality |
| Anthropic Claude | 8-15 sec | High quality |
| Google Gemini | 5-10 sec | Good balance |

**Groq is 5-10x faster** for this use case!

## Cost Comparison (approximate)

For 1000 job applications (~200K tokens total):

| Provider | Cost | Notes |
|----------|------|-------|
| **Groq (Mixtral)** | **$0.20** | 💰 Most affordable |
| OpenAI GPT-4 | $6.00 | Premium quality |
| Anthropic Claude | $4.50 | Premium quality |
| Google Gemini | $2.00 | Good value |

**Groq is ~20x cheaper** than GPT-4!

## Recommended Configuration

For best results with Groq:

```bash
# .env configuration
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_key_here

# Use Mixtral for best quality
GROQ_MODEL=mixtral-8x7b-32768
GROQ_VISION_MODEL=llama-3.2-90b-vision-preview

# Keep default temperature
GROQ_TEMPERATURE=0.7

# Quality settings (may want to adjust for Groq)
MIN_EVALUATION_SCORE=7.5  # Slightly lower for open models
MAX_CORRECTION_ITERATIONS=3
```

## Tips for Using Groq

### 1. Adjust Evaluation Threshold

Open models may score slightly differently than GPT-4:

```bash
# Recommended for Groq
MIN_EVALUATION_SCORE=7.5  # vs 8.0 for GPT-4
```

### 2. Use Faster Models for Iterations

Switch to `llama-3.1-8b-instant` for correction iterations to speed up the loop:

```bash
# In config.py or dynamically in code
GROQ_MODEL=llama-3.1-8b-instant  # For speed
```

### 3. Monitor Token Usage

Groq provides detailed usage metrics in their console:
- Track tokens per request
- Monitor rate limits
- View cost breakdown

### 4. Test Thoroughly

While Groq is very capable, always:
- Keep `DRY_RUN=true` for initial testing
- Review generated emails carefully
- Adjust prompts if needed for open models

## Limitations

- **Context window**: Smaller than GPT-4 (8-32K vs 128K)
- **Vision**: Fewer vision models available
- **Fine-tuning**: Not all models support fine-tuning
- **Rate limits**: Free tier has limits (but very generous)

## Troubleshooting

### "GROQ_API_KEY not configured"
→ Check `.env` has `GROQ_API_KEY=gsk-...`

### "Model not found"
→ Check model name is correct:
- `mixtral-8x7b-32768` ✅
- `mixtral-8x7b` ❌ (missing context size)

### "Rate limit exceeded"
→ Free tier limits reached. Options:
1. Wait (limits reset hourly/daily)
2. Upgrade to paid tier
3. Switch to different model temporarily

### Slow performance
→ Check your internet connection. Groq servers are very fast, but network can be bottleneck.

## Example: Complete Workflow

```bash
# 1. Setup
cp .env.example .env
# Edit .env with Groq key

# 2. Install
pip install -r requirements.txt

# 3. Run
uvicorn app.main:app --reload

# 4. Apply (via API)
curl -X POST http://localhost:8000/apply/text \
  -H "Content-Type: application/json" \
  -d '{"text": "Software Engineer job posting..."}'

# Result: Email generated in 2-3 seconds! ⚡
```

## Switching Between Providers

You can easily switch between Groq and other providers:

```bash
# Try Groq for speed
LLM_PROVIDER=groq
GROQ_API_KEY=gsk-...

# Switch to OpenAI for comparison
# LLM_PROVIDER=openai
# OPENAI_API_KEY=sk-...
```

No code changes needed - just update `.env` and restart!

## Community & Support

- **Groq Docs**: https://docs.groq.com/
- **Groq Discord**: https://groq.com/discord
- **Model Info**: https://console.groq.com/docs/models
- **Pricing**: https://groq.com/pricing/

## Conclusion

Groq is an excellent choice for the AI Job Applier:
- ⚡ **Speed**: 10x faster iterations
- 💰 **Cost**: 20x cheaper
- 🔓 **Open**: Use Llama, Mixtral, Gemma
- 🚀 **Easy**: Drop-in replacement

Perfect for high-volume job applications!

---

**Happy job hunting with Groq! 🚀⚡**
