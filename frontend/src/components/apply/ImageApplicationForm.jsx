import { useEffect, useState } from 'react'
import PropTypes from 'prop-types'
import { Clipboard } from 'lucide-react'
import FileDropzone from '../ui/FileDropzone'
import Button from '../ui/Button'
import Card from '../ui/Card'
import { notifyError } from '../../lib/notifications'

export default function ImageApplicationForm({ onSubmit, isSubmitting }) {
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [error, setError] = useState('')
  const [shareToExplore, setShareToExplore] = useState(true)

  useEffect(() => {
    if (!file) {
      setPreviewUrl('')
      return undefined
    }
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  useEffect(() => {
    const paste = (event) => {
      const image = [...(event.clipboardData?.items ?? [])].find((item) => item.type.startsWith('image/'))
      if (!image) return
      const pasted = image.getAsFile()
      if (!pasted) return
      setError('')
      const accepted = ['image/png', 'image/jpeg', 'image/webp']
      if (!accepted.includes(pasted.type)) {
        setError('Upload a PNG, JPG, or WebP screenshot.')
        return
      }
      if (pasted.size > 5 * 1024 * 1024) {
        setError('Screenshot must be 5 MB or smaller.')
        return
      }
      setFile(pasted)
    }
    window.addEventListener('paste', paste)
    return () => window.removeEventListener('paste', paste)
  }, [])

  const selectFile = (selected) => {
    setError('')
    if (!selected) return
    const accepted = ['image/png', 'image/jpeg', 'image/webp']
    if (!accepted.includes(selected.type)) {
      setError('Upload a PNG, JPG, or WebP screenshot.')
      return
    }
    if (selected.size > 5 * 1024 * 1024) {
      setError('Screenshot must be 5 MB or smaller.')
      return
    }
    setFile(selected)
  }

  const pasteFromClipboard = async () => {
    try {
      const items = await navigator.clipboard.read()
      const imageItem = items.find((item) => item.types.some((type) => type.startsWith('image/')))
      if (!imageItem) {
        setError('No image found on the clipboard.')
        return
      }
      const type = imageItem.types.find((value) => value.startsWith('image/'))
      const blob = await imageItem.getType(type)
      selectFile(new File([blob], 'pasted-screenshot.png', { type }))
    } catch {
      notifyError('Clipboard access was blocked. Use Ctrl/Cmd + V after copying an image.')
    }
  }

  return (
    <Card className="p-5 sm:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="font-bold text-ink-900 dark:text-white">Upload a screenshot</h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            PNG, JPG, or WebP · maximum 5 MB
          </p>
        </div>
        <Button type="button" variant="secondary" size="sm" onClick={pasteFromClipboard}>
          <Clipboard size={15} />
          Paste image
        </Button>
      </div>

      <div className="mt-5">
        <FileDropzone
          accept="image/png,image/jpeg,image/webp"
          maxSizeMb={5}
          onFile={selectFile}
          previewUrl={previewUrl}
          fileName={file?.name}
          onRemove={() => setFile(null)}
        />
        {error && <p className="mt-2 text-sm font-semibold text-red-600" role="alert">{error}</p>}
      </div>

      <div className="mt-5 flex justify-end">
        <Button
          type="button"
          disabled={!file}
          isLoading={isSubmitting}
          onClick={() => file && onSubmit({ file, shareToExplore })}
        >
          Analyze screenshot
        </Button>
      </div>
      <label className="mt-4 flex items-start gap-3 text-sm text-slate-600 dark:text-slate-300">
        <input
          type="checkbox"
          checked={shareToExplore}
          onChange={(event) => setShareToExplore(event.target.checked)}
          className="mt-0.5 h-4 w-4 accent-ink-900"
        />
        <span>
          <span className="font-semibold text-ink-900 dark:text-white">
            Share this job in Explore
          </span>
          <span className="mt-1 block text-xs text-slate-500 dark:text-slate-400">
            Only cleaned job details are shared. Your profile, notes, screenshot, and application stay private.
          </span>
        </span>
      </label>
    </Card>
  )
}

ImageApplicationForm.propTypes = {
  onSubmit: PropTypes.func.isRequired,
  isSubmitting: PropTypes.bool,
}
