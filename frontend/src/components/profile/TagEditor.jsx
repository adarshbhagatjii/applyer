import { useState } from 'react'
import PropTypes from 'prop-types'
import { Plus, X } from 'lucide-react'
import { cx } from '../../lib/utils'

export default function TagEditor({ label, value = [], onChange }) {
  const [draft, setDraft] = useState('')
  const addTag = () => {
    const next = draft.trim()
    if (!next || value.includes(next)) return
    onChange([...value, next])
    setDraft('')
  }

  return (
    <fieldset>
      <legend className="mb-2 text-sm font-bold text-ink-900 dark:text-white">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {value.map((item) => (
          <span
            key={item}
            className="inline-flex items-center gap-1.5 rounded-full border border-mint-400/30 bg-mint-300/15 px-3 py-1.5 text-sm font-semibold text-[#267a67] dark:text-mint-300"
          >
            {item}
            <button
              type="button"
              onClick={() => onChange(value.filter((tag) => tag !== item))}
              className="rounded-full p-0.5 hover:bg-mint-400/20"
              aria-label={`Remove ${item}`}
            >
              <X size={13} />
            </button>
          </span>
        ))}
      </div>
      <div className="mt-3 flex gap-2">
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter') {
              event.preventDefault()
              addTag()
            }
          }}
          placeholder={`Add ${label.toLowerCase()}`}
          className={cx(
            'h-10 min-w-0 flex-1 rounded-xl border border-slate-200 bg-white px-3 text-sm',
            'dark:border-white/10 dark:bg-white/5 dark:text-white',
          )}
        />
        <button
          type="button"
          onClick={addTag}
          className="grid h-10 w-10 place-items-center rounded-xl bg-mint-300 text-ink-950"
          aria-label={`Add ${label}`}
        >
          <Plus size={18} />
        </button>
      </div>
    </fieldset>
  )
}

TagEditor.propTypes = {
  label: PropTypes.string.isRequired,
  value: PropTypes.arrayOf(PropTypes.string),
  onChange: PropTypes.func.isRequired,
}
