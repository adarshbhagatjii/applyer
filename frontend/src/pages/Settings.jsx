import { useEffect, useRef, useState } from 'react'
import PropTypes from 'prop-types'
import { KeyRound, ShieldCheck } from 'lucide-react'
import GmailConnection from '../components/profile/GmailConnection'
import Card from '../components/ui/Card'
import Button from '../components/ui/Button'
import Dialog from '../components/ui/Dialog'
import EmptyState from '../components/ui/EmptyState'
import Skeleton from '../components/ui/Skeleton'
import {
  clearSessionApiKey,
  setSessionApiKey,
} from '../api/llmKey'
import {
  useDeleteApiKey,
  useSaveApiKey,
  useSettings,
  useTestLlm,
  useUpdateSettings,
} from '../hooks/useSettings'
import { getApiErrorMessage } from '../lib/errors'
import { getDefaultModel, getProviderModels, LLM_PROVIDERS } from '../lib/llmModels'
import { notifyError, notifySuccess } from '../lib/notifications'

const CUSTOM_MODEL_VALUE = '__custom__'

function ModelSelect({
  label,
  value,
  options,
  allowEmpty,
  emptyLabel,
  placeholder,
  inputClass,
  onChange,
}) {
  const isPreset = options.some((option) => option.value === value)
  const [customMode, setCustomMode] = useState(() => Boolean(value) && !isPreset)
  const showCustomInput = customMode || (Boolean(value) && !isPreset)
  const selectValue = showCustomInput ? CUSTOM_MODEL_VALUE : value

  const handleSelectChange = (nextValue) => {
    if (nextValue === CUSTOM_MODEL_VALUE) {
      setCustomMode(true)
      if (isPreset) onChange('')
      return
    }
    setCustomMode(false)
    onChange(nextValue)
  }

  return (
    <div className="text-sm font-bold">
      <label className="block">
        {label}
        <select
          className={inputClass}
          value={selectValue}
          onChange={(event) => handleSelectChange(event.target.value)}
        >
          {allowEmpty && <option value="">{emptyLabel}</option>}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
          <option value={CUSTOM_MODEL_VALUE}>Custom model…</option>
        </select>
      </label>
      {showCustomInput && (
        <input
          className={inputClass}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          aria-label={`Custom ${label.toLowerCase()}`}
        />
      )}
    </div>
  )
}

ModelSelect.propTypes = {
  label: PropTypes.string.isRequired,
  value: PropTypes.string.isRequired,
  options: PropTypes.arrayOf(
    PropTypes.shape({
      value: PropTypes.string.isRequired,
      label: PropTypes.string.isRequired,
    }),
  ).isRequired,
  allowEmpty: PropTypes.bool,
  emptyLabel: PropTypes.string,
  placeholder: PropTypes.string,
  inputClass: PropTypes.string.isRequired,
  onChange: PropTypes.func.isRequired,
}

export default function Settings() {
  const query = useSettings()
  const update = useUpdateSettings()
  const saveKey = useSaveApiKey()
  const deleteKey = useDeleteApiKey()
  const test = useTestLlm()
  const [draft, setDraft] = useState(null)
  const [apiKeyInput, setApiKeyInput] = useState('')
  const [saveApiKeyChecked, setSaveApiKeyChecked] = useState(false)
  const [confirmLive, setConfirmLive] = useState(false)
  const keyInputRef = useRef(null)

  useEffect(() => {
    if (!query.data) return
    setDraft({
      dry_run: query.data.dry_run,
      free_llm: query.data.free_llm,
      rapid_ocr: query.data.rapid_ocr,
      llm_provider: query.data.llm_provider,
      model_name: query.data.model_name ?? '',
      vision_model_name: query.data.vision_model_name ?? '',
      temperature: query.data.temperature,
    })
  }, [query.data])

  if (query.isLoading || !draft) {
    return (
      <div className="space-y-5" aria-busy="true" aria-label="Loading settings">
        <Skeleton className="h-16 w-full" />
        <Skeleton className="h-72 w-full" />
        <Skeleton className="h-56 w-full" />
      </div>
    )
  }

  if (query.isError) {
    return (
      <EmptyState
        title="Settings unavailable"
        description={getApiErrorMessage(query.error)}
        action={<Button variant="secondary" onClick={() => query.refetch()}>Try again</Button>}
      />
    )
  }

  const patch = (field, value) => setDraft((current) => ({ ...current, [field]: value }))
  const savedKey = query.data.saved_api_keys?.[draft.llm_provider]
  const temperatureMax = ['anthropic', 'google'].includes(draft.llm_provider) ? 1 : 2
  const inputClass =
    'mt-2 h-11 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white'

  const handleProviderChange = (provider) => {
    const isSavedProvider = provider === query.data.llm_provider
    const nextMaxTemp = ['anthropic', 'google'].includes(provider) ? 1 : 2
    setDraft((current) => ({
      ...current,
      llm_provider: provider,
      model_name: isSavedProvider
        ? (query.data.model_name ?? getDefaultModel(provider, 'text'))
        : getDefaultModel(provider, 'text'),
      vision_model_name: isSavedProvider
        ? (query.data.vision_model_name ?? getDefaultModel(provider, 'vision'))
        : getDefaultModel(provider, 'vision'),
      temperature: Math.min(current.temperature, nextMaxTemp),
    }))
    setApiKeyInput('')
    clearSessionApiKey()
  }

  const handleApiKeyChange = (value) => {
    setApiKeyInput(value)
    setSessionApiKey(value)
  }

  const saveSettings = async () => {
    if (draft.llm_provider !== 'groq' && !draft.model_name.trim()) {
      notifyError(`Enter a model name for ${draft.llm_provider}.`)
      return
    }
    try {
      await update.mutateAsync({
        ...draft,
        model_name: draft.model_name.trim() || null,
        vision_model_name: draft.vision_model_name.trim() || null,
        temperature: Number(draft.temperature),
      })
      if (saveApiKeyChecked && apiKeyInput.trim()) {
        await saveKey.mutateAsync(apiKeyInput.trim())
        setApiKeyInput('')
        setSaveApiKeyChecked(false)
        clearSessionApiKey()
      }
      notifySuccess('Settings saved.')
    } catch (error) {
      notifyError(getApiErrorMessage(error))
    }
  }

  const beginLiveMode = () => {
    if (!query.data.gmail_connected) {
      notifyError('Connect Gmail before turning off dry run.')
      return
    }
    setConfirmLive(true)
  }

  const confirmLiveMode = () => {
    patch('dry_run', false)
    setConfirmLive(false)
  }

  const replaceKey = () => {
    setApiKeyInput('')
    clearSessionApiKey()
    keyInputRef.current?.focus()
  }

  const removeKey = async () => {
    try {
      await deleteKey.mutateAsync(draft.llm_provider)
      setApiKeyInput('')
      clearSessionApiKey()
      notifySuccess('Saved API key deleted.')
    } catch (error) {
      notifyError(getApiErrorMessage(error))
    }
  }

  const testConnection = async () => {
    try {
      const result = await test.mutateAsync({
        llm_provider: draft.llm_provider,
        model_name: draft.model_name.trim() || null,
        temperature: Number(draft.temperature),
      })
      notifySuccess(result.message)
    } catch (error) {
      notifyError(getApiErrorMessage(error))
    }
  }

  return (
    <section aria-labelledby="settings-heading" className="mx-auto max-w-4xl space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Personal preferences</p>
          <h1 id="settings-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Settings</h1>
        </div>
        <Button onClick={saveSettings} isLoading={update.isPending || saveKey.isPending}>Save settings</Button>
      </div>

      <GmailConnection />

      <Card className="space-y-5 p-5">
        <h2 className="text-lg font-bold">Workflow behavior</h2>
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            className="mt-1 accent-mint-500"
            checked={draft.dry_run}
            onChange={(event) => {
              if (event.target.checked) patch('dry_run', true)
              else beginLiveMode()
            }}
          />
          <span>
            <span className="block text-sm font-bold">Dry run</span>
            <span className="mt-1 block text-sm text-slate-500">
              Simulate email delivery so no application email is sent.
              {!query.data.allow_live_send && ' Live sending is disabled by the server, so all sends remain dry runs.'}
            </span>
          </span>
        </label>
        {!query.data.allow_live_send && (
          <p role="status" className="rounded-xl bg-amber-50 p-3 text-sm text-amber-900 dark:bg-amber-400/10 dark:text-amber-200">
            The server administrator has disabled live sending. Your setting is saved, but every approval will remain a dry run.
          </p>
        )}
        {!query.data.gmail_connected && (
          <p className="text-sm text-slate-500">
            Connect Gmail above before disabling dry run.
          </p>
        )}
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            className="mt-1 accent-mint-500"
            checked={draft.free_llm}
            onChange={(event) => patch('free_llm', event.target.checked)}
          />
          <span>
            <span className="block text-sm font-bold">Free LLM mode</span>
            <span className="mt-1 block text-sm text-slate-500">Use the combined, lower-usage workflow where supported by your provider.</span>
          </span>
        </label>
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            className="mt-1 accent-mint-500"
            checked={draft.rapid_ocr}
            onChange={(event) => patch('rapid_ocr', event.target.checked)}
          />
          <span>
            <span className="block text-sm font-bold">RapidOCR for screenshots</span>
            <span className="mt-1 block text-sm text-slate-500">Read job screenshots locally and use your text model instead of a vision model.</span>
          </span>
        </label>
      </Card>

      <Card className="space-y-5 p-5">
        <div>
          <h2 className="text-lg font-bold">Language model</h2>
          <p className="mt-1 text-sm text-slate-500">Your provider settings and credentials are isolated from other accounts.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm font-bold">Provider
            <select
              className={inputClass}
              value={draft.llm_provider}
              onChange={(event) => handleProviderChange(event.target.value)}
            >
              {LLM_PROVIDERS.map((provider) => <option key={provider} value={provider}>{provider}</option>)}
            </select>
          </label>
          <label className="text-sm font-bold">Temperature ({draft.temperature})
            <input
              type="range"
              min="0"
              max={temperatureMax}
              step="0.05"
              className="mt-4 w-full accent-mint-500"
              value={draft.temperature}
              onChange={(event) => patch('temperature', Number(event.target.value))}
            />
          </label>
          <ModelSelect
            key={`${draft.llm_provider}-model`}
            label="Model name"
            value={draft.model_name}
            options={getProviderModels(draft.llm_provider, 'text')}
            allowEmpty={draft.llm_provider === 'groq'}
            emptyLabel="Server default model"
            placeholder={draft.llm_provider === 'groq' ? 'Server default model' : 'Enter custom model ID'}
            inputClass={inputClass}
            onChange={(value) => patch('model_name', value)}
          />
          <ModelSelect
            key={`${draft.llm_provider}-vision`}
            label="Vision model name"
            value={draft.vision_model_name}
            options={getProviderModels(draft.llm_provider, 'vision')}
            allowEmpty
            emptyLabel={draft.rapid_ocr ? 'Optional (RapidOCR enabled)' : 'None (needed for screenshots)'}
            placeholder={draft.rapid_ocr ? 'Optional with RapidOCR enabled' : 'Enter custom vision model ID'}
            inputClass={inputClass}
            onChange={(value) => patch('vision_model_name', value)}
          />
        </div>

        <div className="rounded-2xl border border-slate-200 p-4 dark:border-white/10">
          <div className="flex items-center gap-2">
            <KeyRound size={18} className="text-mint-500" />
            <h3 className="font-bold">Provider API key</h3>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            {draft.llm_provider === 'groq'
              ? 'Groq can use the server default key, or you can provide your own.'
              : 'An API key for this provider is required. Server keys are never used for this provider.'}
          </p>
          {savedKey && (
            <p className="mt-3 text-sm font-semibold" aria-label="Saved API key">
              Saved key: ••••{savedKey}
            </p>
          )}
          <input
            ref={keyInputRef}
            type="password"
            autoComplete="new-password"
            className={inputClass}
            value={apiKeyInput}
            onChange={(event) => handleApiKeyChange(event.target.value)}
            placeholder={savedKey ? `Replace saved key ••••${savedKey}` : 'Enter an API key'}
            aria-label="Provider API key"
          />
          <label className="mt-3 flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="accent-mint-500"
              checked={saveApiKeyChecked}
              onChange={(event) => setSaveApiKeyChecked(event.target.checked)}
            />
            Save API key encrypted on this server
          </label>
          {!saveApiKeyChecked && apiKeyInput && (
            <p className="mt-2 text-xs text-slate-500">This key is held in browser memory only and will be forgotten on reload.</p>
          )}
          <div className="mt-4 flex flex-wrap gap-2">
            <Button variant="secondary" onClick={testConnection} isLoading={test.isPending}>Test connection</Button>
            {savedKey && <Button variant="ghost" onClick={replaceKey}>Replace</Button>}
            {savedKey && (
              <Button variant="danger" onClick={removeKey} isLoading={deleteKey.isPending}>Delete saved key</Button>
            )}
          </div>
          {test.isError && <p className="mt-3 text-sm text-red-600" role="alert">{getApiErrorMessage(test.error)}</p>}
        </div>
      </Card>

      <Card className="flex items-start gap-3 p-4">
        <ShieldCheck className="mt-0.5 shrink-0 text-mint-500" size={18} />
        <p className="text-sm text-slate-600 dark:text-slate-300">
          API keys are never returned by the API or stored in workflow state. Unsaved keys are sent only in a request header when the application calls an LLM.
        </p>
      </Card>

      <Dialog
        open={confirmLive}
        title="Turn off dry run?"
        description="Approving an application may send a real email from your connected Gmail account. Review each draft before confirming."
        onClose={() => setConfirmLive(false)}
      >
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setConfirmLive(false)}>Keep dry run on</Button>
          <Button variant="danger" onClick={confirmLiveMode}>Turn off dry run</Button>
        </div>
      </Dialog>
    </section>
  )
}
