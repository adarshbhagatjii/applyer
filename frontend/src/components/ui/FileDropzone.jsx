import { useRef, useState } from 'react'
import PropTypes from 'prop-types'
import { FileImage, UploadCloud } from 'lucide-react'
import { cx } from '../../lib/utils'

export default function FileDropzone({
  accept,
  maxSizeMb = 5,
  onFile,
  title = 'Drop a file here',
  description = 'or click to browse',
  previewUrl,
  fileName,
  onRemove,
}) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  const selectFile = (file) => {
    if (!file) return
    onFile(file)
  }

  return (
    <div>
      {previewUrl ? (
        <div className="relative overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 dark:border-white/10 dark:bg-white/5">
          <img
            src={previewUrl}
            alt="Selected screenshot preview"
            className="max-h-72 w-full object-contain"
          />
          <button
            type="button"
            onClick={onRemove}
            className="absolute right-3 top-3 rounded-lg bg-ink-950/80 px-3 py-1.5 text-xs font-bold text-white backdrop-blur"
          >
            Remove
          </button>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          onDragEnter={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragOver={(event) => event.preventDefault()}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault()
            setDragging(false)
            selectFile(event.dataTransfer?.files?.[0])
          }}
          className={cx(
            'flex min-h-52 w-full flex-col items-center justify-center rounded-3xl border-2 border-dashed px-6 text-center transition',
            dragging
              ? 'border-mint-400 bg-mint-300/10'
              : 'border-slate-300 bg-slate-50 hover:border-mint-400 dark:border-white/15 dark:bg-white/[0.03]',
          )}
        >
          <span className="grid h-12 w-12 place-items-center rounded-2xl bg-mint-300 text-ink-950">
            <UploadCloud size={22} aria-hidden="true" />
          </span>
          <span className="mt-4 font-bold text-ink-900 dark:text-white">{title}</span>
          <span className="mt-1 text-sm text-slate-500 dark:text-slate-400">{description}</span>
          <span className="mt-3 text-xs text-slate-400">Maximum {maxSizeMb} MB</span>
        </button>
      )}
      {fileName && !previewUrl && (
        <div className="mt-3 flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
          <FileImage size={16} />
          {fileName}
        </div>
      )}
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="sr-only"
        onChange={(event) => selectFile(event.target.files?.[0])}
      />
    </div>
  )
}

FileDropzone.propTypes = {
  accept: PropTypes.string,
  maxSizeMb: PropTypes.number,
  onFile: PropTypes.func.isRequired,
  title: PropTypes.string,
  description: PropTypes.string,
  previewUrl: PropTypes.string,
  fileName: PropTypes.string,
  onRemove: PropTypes.func,
}
