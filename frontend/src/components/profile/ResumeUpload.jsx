import { useState } from 'react'
import PropTypes from 'prop-types'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { FileText, ShieldCheck } from 'lucide-react'
import FileDropzone from '../ui/FileDropzone'
import Button from '../ui/Button'
import Card from '../ui/Card'

const emailSchema = z.object({
  email: z.string().email('Enter a valid email address').or(z.literal('')),
})

export default function ResumeUpload({ onUpload, isUploading }) {
  const [file, setFile] = useState(null)
  const [fileError, setFileError] = useState('')
  const { register, handleSubmit, formState: { errors } } = useForm({
    resolver: zodResolver(emailSchema),
    defaultValues: { email: '' },
  })

  const selectFile = (selected) => {
    setFileError('')
    if (!selected) return
    if (selected.type !== 'application/pdf' && !selected.name?.toLowerCase().endsWith('.pdf')) {
      setFileError('Only PDF resumes are supported.')
      return
    }
    if (selected.size > 5 * 1024 * 1024) {
      setFileError('Resume must be 5 MB or smaller.')
      return
    }
    setFile(selected)
  }

  const submit = (values) => {
    if (!file) {
      setFileError('Choose a PDF resume to continue.')
      return
    }
    onUpload({ file, email: values.email || undefined })
  }

  return (
    <Card className="mx-auto max-w-3xl p-5 sm:p-8">
      <div className="flex items-start gap-4">
        <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-mint-300 text-ink-950">
          <FileText size={22} />
        </span>
        <div>
          <h1 className="text-2xl font-bold text-ink-900 dark:text-white">Create your profile</h1>
          <p className="mt-1 text-sm leading-6 text-slate-500 dark:text-slate-400">
            Upload a PDF resume to extract your experience, education, and skills.
          </p>
        </div>
      </div>

      <div className="mt-6">
        <FileDropzone
          accept=".pdf,application/pdf"
          maxSizeMb={5}
          onFile={selectFile}
          onRemove={() => setFile(null)}
          fileName={file?.name}
          title={file ? 'Resume selected' : 'Drop your resume here'}
          description={file ? 'Click below to start parsing' : 'PDF only, up to 5 MB'}
        />
        {fileError && (
          <p className="mt-2 text-sm font-semibold text-red-600" role="alert">
            {fileError}
          </p>
        )}
      </div>

      <form className="mt-5" onSubmit={handleSubmit(submit)} noValidate>
        <label htmlFor="resume-email" className="mb-2 block text-sm font-bold text-ink-900 dark:text-white">
          Email address <span className="font-normal text-slate-400">(optional fallback)</span>
        </label>
        <input
          id="resume-email"
          type="email"
          {...register('email')}
          placeholder="you@example.com"
          className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white"
        />
        {errors.email && (
          <p className="mt-2 text-sm text-red-600" role="alert">{errors.email.message}</p>
        )}
        <div className="mt-5 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
            <ShieldCheck size={15} className="text-mint-500" />
            Resume data stays in your local backend.
          </p>
          <Button type="submit" isLoading={isUploading} disabled={!file}>
            Upload & parse
          </Button>
        </div>
      </form>
    </Card>
  )
}

ResumeUpload.propTypes = {
  onUpload: PropTypes.func.isRequired,
  isUploading: PropTypes.bool,
}
