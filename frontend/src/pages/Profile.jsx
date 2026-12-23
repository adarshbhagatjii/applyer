import { useEffect, useState } from 'react'
import { AlertTriangle, RotateCcw } from 'lucide-react'
import { useProfile, useUpdateProfile, useUploadResume } from '../hooks/useProfile'
import ResumeUpload from '../components/profile/ResumeUpload'
import ProfileViewer from '../components/profile/ProfileViewer'
import ProfileSection from '../components/profile/ProfileSection'
import GmailConnection from '../components/profile/GmailConnection'
import TagEditor from '../components/profile/TagEditor'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import Skeleton from '../components/ui/Skeleton'
import EmptyState from '../components/ui/EmptyState'
import { notifyError, notifySuccess } from '../lib/notifications'
import { toArray } from '../lib/utils'
import { getApiErrorMessage, getSuggestedAction } from '../lib/errors'

export default function Profile() {
  const profileQuery = useProfile()
  const uploadResume = useUploadResume()
  const updateProfile = useUpdateProfile()
  const [draft, setDraft] = useState(null)
  const [reuploading, setReuploading] = useState(false)

  useEffect(() => {
    const profile = profileQuery.data?.profile
    if (profile) {
      setDraft({
        full_name: profile.full_name ?? '',
        email: profile.email ?? '',
        phone: profile.phone ?? '',
        location: profile.location ?? '',
        summary: profile.summary ?? '',
        linkedin_url: profile.linkedin_url ?? '',
        github_url: profile.github_url ?? '',
        portfolio_url: profile.portfolio_url ?? '',
        technical_skills: toArray(profile.technical_skills),
        soft_skills: toArray(profile.soft_skills),
        languages: toArray(profile.languages),
      })
    }
  }, [profileQuery.data])

  const handleUpload = (values) => {
    uploadResume.mutate(values, {
      onSuccess: (data) => {
        notifySuccess(data?.message || 'Resume parsed successfully.')
      },
      onError: (error) => notifyError(getApiErrorMessage(error)),
    })
  }

  const saveProfile = () => {
    if (!draft) return

    const optionalText = (value) => {
      const normalized = typeof value === 'string' ? value.trim() : ''
      return normalized || null
    }

    const normalizedLinks = {}
    for (const field of ['linkedin_url', 'github_url', 'portfolio_url']) {
      const value = typeof draft[field] === 'string' ? draft[field].trim() : ''
      if (!value) {
        normalizedLinks[field] = null
        continue
      }
      try {
        const parsed = new URL(value)
        if (!['http:', 'https:'].includes(parsed.protocol)) throw new Error('Invalid protocol')
        normalizedLinks[field] = parsed.toString()
      } catch {
        notifyError(`${field.replaceAll('_', ' ')} should be a valid http(s) URL, or left empty.`)
        return
      }
    }

    const fullName = typeof draft.full_name === 'string' ? draft.full_name.trim() : ''
    const email = typeof draft.email === 'string' ? draft.email.trim() : ''
    if (!fullName) {
      notifyError('Full name is required.')
      return
    }
    if (!email) {
      notifyError('Email is required.')
      return
    }

    const payload = {
      full_name: fullName,
      email,
      phone: optionalText(draft.phone),
      location: optionalText(draft.location),
      summary: optionalText(draft.summary),
      ...normalizedLinks,
      technical_skills: toArray(draft.technical_skills),
      soft_skills: toArray(draft.soft_skills),
      languages: toArray(draft.languages),
    }

    updateProfile.mutate(payload, {
      onSuccess: (data) => notifySuccess(data?.message || 'Profile saved successfully.'),
      onError: (error) => notifyError(`${getApiErrorMessage(error)} ${getSuggestedAction(error)}`),
    })
  }

  if (profileQuery.isLoading) {
    return (
      <div className="space-y-5" aria-busy="true" aria-label="Loading profile">
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-56 w-full" />
        <Skeleton className="h-72 w-full" />
      </div>
    )
  }

  if (profileQuery.isError) {
    if (profileQuery.error?.status === 404) {
      return (
        <div className="space-y-5">
          <GmailConnection />
          <ResumeUpload onUpload={handleUpload} isUploading={uploadResume.isPending} />
        </div>
      )
    }
    return (
      <EmptyState
        title="Profile unavailable"
        description={`${getApiErrorMessage(profileQuery.error)} ${getSuggestedAction(profileQuery.error)}`}
        action={<Button variant="secondary" onClick={() => profileQuery.refetch()}>Try again</Button>}
      />
    )
  }

  const profile = profileQuery.data?.profile ?? {}
  if (reuploading) {
    return (
      <div className="space-y-4">
        <ResumeUpload onUpload={(values) => {
          handleUpload(values)
          setReuploading(false)
        }} isUploading={uploadResume.isPending} />
        <div className="text-center">
          <Button variant="ghost" onClick={() => setReuploading(false)}>Cancel re-upload</Button>
        </div>
      </div>
    )
  }
  if (!draft) return null

  const setField = (field, value) => setDraft((current) => ({ ...current, [field]: value }))
  const inputClass =
    'h-11 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white'

  return (
    <section aria-labelledby="profile-heading" className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-mint-500">Career identity</p>
          <h1 id="profile-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
            My Profile
          </h1>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={() => setDraft({
              full_name: profile.full_name ?? '',
              email: profile.email ?? '',
              phone: profile.phone ?? '',
              location: profile.location ?? '',
              summary: profile.summary ?? '',
              linkedin_url: profile.linkedin_url ?? '',
              github_url: profile.github_url ?? '',
              portfolio_url: profile.portfolio_url ?? '',
              technical_skills: toArray(profile.technical_skills),
              soft_skills: toArray(profile.soft_skills),
              languages: toArray(profile.languages),
            })}
          >
            <RotateCcw size={16} />
            Reset
          </Button>
          <Button onClick={saveProfile} isLoading={updateProfile.isPending}>Save changes</Button>
        </div>
      </div>

      <Card className="flex items-start gap-3 rounded-2xl border-amber-300/60 bg-amber-50 p-4 shadow-none dark:border-amber-400/20 dark:bg-amber-400/10">
        <AlertTriangle className="mt-0.5 shrink-0 text-amber-600" size={18} />
        <p className="text-sm font-semibold text-amber-900 dark:text-amber-200">
          Review your parsed profile carefully. Emails are generated only from this data.
        </p>
      </Card>

      <GmailConnection />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <div className="space-y-5">
          <ProfileSection title="Contact & Summary">
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="text-sm font-bold">Full name
                <input className={`${inputClass} mt-2`} value={draft.full_name} onChange={(e) => setField('full_name', e.target.value)} />
              </label>
              <label className="text-sm font-bold">Email
                <input type="email" className={`${inputClass} mt-2`} value={draft.email} onChange={(e) => setField('email', e.target.value)} />
              </label>
              <label className="text-sm font-bold">Phone
                <input className={`${inputClass} mt-2`} value={draft.phone} onChange={(e) => setField('phone', e.target.value)} />
              </label>
              <label className="text-sm font-bold">Location
                <input className={`${inputClass} mt-2`} value={draft.location} onChange={(e) => setField('location', e.target.value)} />
              </label>
            </div>
            <label className="mt-4 block text-sm font-bold">Professional summary
              <textarea
                rows={5}
                className="mt-2 w-full rounded-xl border border-slate-200 bg-white p-3 text-sm dark:border-white/10 dark:bg-white/5 dark:text-white"
                value={draft.summary}
                onChange={(e) => setField('summary', e.target.value)}
              />
            </label>
          </ProfileSection>

          <ProfileSection title="Links">
            <div className="grid gap-3">
              {[
                ['linkedin_url', 'LinkedIn'],
                ['github_url', 'GitHub'],
                ['portfolio_url', 'Portfolio'],
              ].map(([field, label]) => (
                <label key={field} className="text-sm font-bold">{label}
                  <input
                    type="url"
                    className={`${inputClass} mt-2`}
                    value={draft[field]}
                    onChange={(e) => setField(field, e.target.value)}
                  />
                </label>
              ))}
            </div>
          </ProfileSection>
        </div>

        <div className="space-y-5">
          <ProfileSection title="Skills" description="Keep this list precise and based on real experience.">
            <div className="space-y-6">
              <TagEditor label="Technical skills" value={draft.technical_skills} onChange={(value) => setField('technical_skills', value)} />
              <TagEditor label="Soft skills" value={draft.soft_skills} onChange={(value) => setField('soft_skills', value)} />
              <TagEditor label="Languages" value={draft.languages} onChange={(value) => setField('languages', value)} />
            </div>
          </ProfileSection>
          <ProfileViewer profile={profile} />
        </div>
      </div>

      <div>
        <Button variant="secondary" onClick={() => setReuploading(true)}>
          Re-upload a resume
        </Button>
      </div>
    </section>
  )
}
