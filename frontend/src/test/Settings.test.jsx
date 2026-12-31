import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { http, HttpResponse } from 'msw'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import Settings from '../pages/Settings'
import { clearSessionApiKey, getSessionApiKey } from '../api/llmKey'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }))
afterEach(() => {
  server.resetHandlers()
  clearSessionApiKey()
  vi.unstubAllGlobals()
})
afterAll(() => server.close())

function renderSettings() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <Settings />
    </QueryClientProvider>,
  )
}

describe('Settings page', () => {
  it('keeps unsaved API keys in memory and sends them only to the LLM test endpoint', async () => {
    const user = userEvent.setup()
    const storage = {
      getItem: vi.fn(() => null),
      setItem: vi.fn(),
      removeItem: vi.fn(),
    }
    vi.stubGlobal('localStorage', storage)
    let receivedHeader = null
    let receivedBody = null
    server.use(
      http.post('http://localhost:8000/settings/test-llm', async ({ request }) => {
        receivedHeader = request.headers.get('X-LLM-API-Key')
        receivedBody = await request.json()
        return HttpResponse.json({ valid: true, message: 'LLM connection successful.' })
      }),
    )
    renderSettings()

    await screen.findByRole('heading', { name: 'Settings' })
    const saveCheckbox = screen.getByRole('checkbox', {
      name: 'Save API key encrypted on this server',
    })
    expect(saveCheckbox).not.toBeChecked()
    await user.selectOptions(screen.getByLabelText('Provider'), 'nvidia')
    const apiKey = 'unsaved-example-key'
    await user.type(screen.getByLabelText('Provider API key'), apiKey)
    expect(getSessionApiKey()).toBe(apiKey)
    expect(storage.setItem).not.toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: 'Test connection' }))
    await waitFor(() => expect(receivedHeader).toBe(apiKey))
    expect(receivedBody).toEqual({
      llm_provider: 'nvidia',
      model_name: 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning',
      temperature: 0.2,
    })
  })

  it('shows provider-specific model dropdowns and updates options on provider change', async () => {
    const user = userEvent.setup()
    renderSettings()

    await screen.findByRole('heading', { name: 'Settings' })
    const providerSelect = screen.getByLabelText('Provider')
    const modelSelect = screen.getByLabelText('Model name')
    const visionSelect = screen.getByLabelText('Vision model name')

    expect(modelSelect.tagName).toBe('SELECT')
    expect(visionSelect.tagName).toBe('SELECT')
    expect(modelSelect).toHaveValue('openai/gpt-oss-120b')
    expect(visionSelect).toHaveValue('qwen/qwen3.8-27b')

    await user.selectOptions(providerSelect, 'openai')
    expect(screen.getByLabelText('Model name')).toHaveValue('gpt-6.3-astra')
    expect(screen.getByLabelText('Vision model name')).toHaveValue('gpt-6.3-astra')

    await user.selectOptions(providerSelect, 'anthropic')
    expect(screen.getByLabelText('Model name')).toHaveValue('claude-sonnet-5-6')

    await user.selectOptions(providerSelect, 'google')
    expect(screen.getByLabelText('Model name')).toHaveValue('gemini-4-hydrogen')

    await user.selectOptions(providerSelect, 'nvidia')
    expect(screen.getByLabelText('Model name')).toHaveValue(
      'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning',
    )
    expect(screen.getByLabelText('Vision model name')).toHaveValue(
      'nvidia/nemotron-3.5-super-vl-120b-a12b',
    )
  })

  it('supports entering a custom model ID from the dropdown', async () => {
    const user = userEvent.setup()
    let savedPayload = null
    server.use(
      http.put('http://localhost:8000/settings', async ({ request }) => {
        savedPayload = await request.json()
        return HttpResponse.json({
          ...savedPayload,
          api_key_saved: false,
          api_key_last4: null,
          saved_api_keys: {},
          gmail_connected: true,
          allow_live_send: false,
          effective_dry_run: true,
        })
      }),
    )
    renderSettings()

    await screen.findByRole('heading', { name: 'Settings' })
    await user.selectOptions(screen.getByLabelText('Model name'), '__custom__')
    const customInput = screen.getByLabelText('Custom model name')
    await user.type(customInput, 'my-custom-model-v1')
    await user.click(screen.getByRole('button', { name: 'Save settings' }))

    await waitFor(() => expect(savedPayload?.model_name).toBe('my-custom-model-v1'))
  })

  it('clamps temperature when switching to a provider with a max of 1', async () => {
    const user = userEvent.setup()
    server.use(
      http.get('http://localhost:8000/settings', () =>
        HttpResponse.json({
          dry_run: true,
          free_llm: false,
          rapid_ocr: false,
          llm_provider: 'groq',
          model_name: 'openai/gpt-oss-120b',
          vision_model_name: 'qwen/qwen3.8-27b',
          temperature: 1.5,
          api_key_saved: false,
          api_key_last4: null,
          saved_api_keys: {},
          gmail_connected: true,
          allow_live_send: false,
          effective_dry_run: true,
        }),
      ),
    )
    renderSettings()

    await screen.findByRole('heading', { name: 'Settings' })
    await user.selectOptions(screen.getByLabelText('Provider'), 'anthropic')
    expect(screen.getByRole('slider')).toHaveValue('1')
  })

  it('shows the Gmail sending account card in Settings', async () => {
    renderSettings()

    await screen.findByRole('heading', { name: 'Settings' })
    expect(await screen.findByRole('heading', { name: 'Gmail sending account' })).toBeInTheDocument()
    expect(await screen.findByText(/ada@gmail\.com/i)).toBeInTheDocument()
  })
})
