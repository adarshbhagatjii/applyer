export const LLM_PROVIDERS = ['groq', 'openai', 'anthropic', 'google', 'nvidia']

export const PROVIDER_MODELS = {
  groq: {
    text: [
      { value: 'openai/gpt-oss-120b', label: 'GPT-OSS 120B (openai/gpt-oss-120b)' },
      { value: 'openai/gpt-oss-20b', label: 'GPT-OSS 20B (openai/gpt-oss-20b)' },
      { value: 'qwen/qwen3.8-27b', label: 'Qwen 3.8 27B (qwen/qwen3.8-27b)' },
      { value: 'llama-3.3-70b-versatile', label: 'Llama 3.3 70B Versatile (llama-3.3-70b-versatile)' },
      { value: 'llama-3.1-8b-instant', label: 'Llama 3.1 8B Instant (llama-3.1-8b-instant)' },
    ],
    vision: [
      { value: 'qwen/qwen3.8-27b', label: 'Qwen 3.8 27B (qwen/qwen3.8-27b)' },
      { value: 'meta-models/muse-spark-open', label: 'Muse Spark Open (meta-models/muse-spark-open)' },
    ],
  },
  openai: {
    text: [
      { value: 'gpt-6.3-astra', label: 'GPT-6.3 Astra (gpt-6.3-astra)' },
      { value: 'gpt-6.2-sol', label: 'GPT-6.2 Sol (gpt-6.2-sol)' },
      { value: 'gpt-6.1-terra', label: 'GPT-6.1 Terra (gpt-6.1-terra)' },
      { value: 'gpt-6-luna', label: 'GPT-6 Luna (gpt-6-luna)' },
      { value: 'gpt-4o', label: 'GPT-4o (gpt-4o)' },
      { value: 'gpt-4o-mini', label: 'GPT-4o mini (gpt-4o-mini)' },
    ],
    vision: [
      { value: 'gpt-6.3-astra', label: 'GPT-6.3 Astra (gpt-6.3-astra)' },
      { value: 'gpt-6.2-sol', label: 'GPT-6.2 Sol (gpt-6.2-sol)' },
      { value: 'gpt-6.1-terra', label: 'GPT-6.1 Terra (gpt-6.1-terra)' },
      { value: 'gpt-6-luna', label: 'GPT-6 Luna (gpt-6-luna)' },
      { value: 'gpt-4o', label: 'GPT-4o (gpt-4o)' },
      { value: 'gpt-4o-mini', label: 'GPT-4o mini (gpt-4o-mini)' },
    ],
  },
  anthropic: {
    text: [
      { value: 'claude-sonnet-5-6', label: 'Claude Sonnet 5.6 (claude-sonnet-5-6)' },
      { value: 'claude-opus-5-6', label: 'Claude Opus 5.6 (claude-opus-5-6)' },
      { value: 'claude-fable-5-2', label: 'Claude Fable 5.2 (claude-fable-5-2)' },
      { value: 'claude-haiku-5-5', label: 'Claude Haiku 5.5 (claude-haiku-5-5)' },
      { value: 'claude-sonnet-5-5', label: 'Claude Sonnet 5.5 (claude-sonnet-5-5)' },
      { value: 'claude-opus-5-5', label: 'Claude Opus 5.5 (claude-opus-5-5)' },
      { value: 'claude-sonnet-4-6', label: 'Claude Sonnet 4.6 (claude-sonnet-4-6)' },
      { value: 'claude-opus-4-6', label: 'Claude Opus 4.6 (claude-opus-4-6)' },
      { value: 'claude-haiku-4-5', label: 'Claude Haiku 4.5 (claude-haiku-4-5)' },
    ],
    vision: [
      { value: 'claude-sonnet-5-6', label: 'Claude Sonnet 5.6 (claude-sonnet-5-6)' },
      { value: 'claude-opus-5-6', label: 'Claude Opus 5.6 (claude-opus-5-6)' },
      { value: 'claude-haiku-5-5', label: 'Claude Haiku 5.5 (claude-haiku-5-5)' },
      { value: 'claude-sonnet-4-6', label: 'Claude Sonnet 4.6 (claude-sonnet-4-6)' },
      { value: 'claude-opus-4-6', label: 'Claude Opus 4.6 (claude-opus-4-6)' },
      { value: 'claude-haiku-4-5', label: 'Claude Haiku 4.5 (claude-haiku-4-5)' },
    ],
  },
  google: {
    text: [
      { value: 'gemini-4-hydrogen', label: 'Gemini 4 Hydrogen (gemini-4-hydrogen)' },
      { value: 'gemini-4-neon', label: 'Gemini 4 Neon (gemini-4-neon)' },
      { value: 'gemini-4-carbon', label: 'Gemini 4 Carbon (gemini-4-carbon)' },
      { value: 'gemini-helium', label: 'Gemini Helium (gemini-helium)' },
      { value: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash Lite (gemini-3.5-flash-lite)' },
    ],
    vision: [
      { value: 'gemini-4-hydrogen', label: 'Gemini 4 Hydrogen (gemini-4-hydrogen)' },
      { value: 'gemini-4-neon', label: 'Gemini 4 Neon (gemini-4-neon)' },
      { value: 'gemini-4-carbon', label: 'Gemini 4 Carbon (gemini-4-carbon)' },
      { value: 'gemini-helium', label: 'Gemini Helium (gemini-helium)' },
      { value: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash Lite (gemini-3.5-flash-lite)' },
    ],
  },
  nvidia: {
    text: [
      {
        value: 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning',
        label: 'Nemotron 3 Nano Omni 30B Reasoning (nvidia/nemotron-3-nano-omni-30b-a3b-reasoning)',
      },
      {
        value: 'nvidia/nemotron-3.5-bolt-e4b',
        label: 'Nemotron 3.5 Bolt E4B (nvidia/nemotron-3.5-bolt-e4b)',
      },
      {
        value: 'nvidia/nemotron-3.5-lightning-30b-a3b',
        label: 'Nemotron 3.5 Lightning 30B (nvidia/nemotron-3.5-lightning-30b-a3b)',
      },
      {
        value: 'nvidia/nemotron-3.5-super-vl-120b-a12b',
        label: 'Nemotron 3.5 Super VL 120B (nvidia/nemotron-3.5-super-vl-120b-a12b)',
      },
      {
        value: 'nvidia/nemotron-3-ultra-550b-a55b',
        label: 'Nemotron 3 Ultra 550B (nvidia/nemotron-3-ultra-550b-a55b)',
      },
      {
        value: 'nvidia/nemotron-3-super-120b-a12b',
        label: 'Nemotron 3 Super 120B (nvidia/nemotron-3-super-120b-a12b)',
      },
      {
        value: 'nvidia/nemotron-3-nano-30b-a3b',
        label: 'Nemotron 3 Nano 30B (nvidia/nemotron-3-nano-30b-a3b)',
      },
    ],
    vision: [
      {
        value: 'nvidia/nemotron-3.5-super-vl-120b-a12b',
        label: 'Nemotron 3.5 Super VL 120B (nvidia/nemotron-3.5-super-vl-120b-a12b)',
      },
      {
        value: 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning',
        label: 'Nemotron 3 Nano Omni 30B Reasoning (nvidia/nemotron-3-nano-omni-30b-a3b-reasoning)',
      },
      {
        value: 'nvidia/nemotron-nano-12b-v2-vl',
        label: 'Nemotron Nano 12B v2 VL (nvidia/nemotron-nano-12b-v2-vl)',
      },
      {
        value: 'nvidia/llama-3.1-nemotron-nano-vl-8b-v1',
        label: 'Llama 3.1 Nemotron Nano VL 8B (nvidia/llama-3.1-nemotron-nano-vl-8b-v1)',
      },
    ],
  },
}

export function getProviderModels(provider, kind = 'text') {
  return PROVIDER_MODELS[provider]?.[kind] ?? []
}

export function getDefaultModel(provider, kind = 'text') {
  return getProviderModels(provider, kind)[0]?.value ?? ''
}
