import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { BriefcaseBusiness } from 'lucide-react'
import { signup } from '../api/auth'
import { useAuth } from '../context/auth-context'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import { getApiErrorMessage } from '../lib/errors'
import { notifyError } from '../lib/notifications'

const schema = z.object({
  name: z.string().trim().min(2, 'Enter your full name'),
  email: z.string().trim().email('Enter a valid email'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
})

export default function Signup() {
  const { isAuthenticated, setSession } = useAuth()
  const navigate = useNavigate()
  const [submitting, setSubmitting] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
  })

  if (isAuthenticated) return <Navigate to="/dashboard" replace />

  const submit = async (values) => {
    setSubmitting(true)
    try {
      const session = await signup(values)
      setSession(session)
      navigate('/dashboard', { replace: true })
    } catch (error) {
      notifyError(getApiErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-[#edf4f2] px-4 py-10 dark:bg-ink-950">
      <Card className="w-full max-w-md p-6 sm:p-8">
        <Link to="/" className="flex items-center gap-3">
          <span className="grid h-11 w-11 place-items-center rounded-2xl bg-mint-300 text-ink-950">
            <BriefcaseBusiness size={21} />
          </span>
          <span className="font-bold text-ink-900 dark:text-white">AI Job Applier</span>
        </Link>
        <h1 className="mt-8 text-2xl font-black text-ink-900 dark:text-white">Create your account</h1>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">Start with your profile, then build applications.</p>
        <form className="mt-6 space-y-4" onSubmit={handleSubmit(submit)} noValidate>
          <label className="block text-sm font-bold">Full name
            <input {...register('name')} className="mt-2 h-11 w-full rounded-xl border border-slate-200 px-3 dark:border-white/10 dark:bg-white/5" />
            {errors.name && <span className="mt-1 block text-xs text-red-600">{errors.name.message}</span>}
          </label>
          <label className="block text-sm font-bold">Email
            <input type="email" {...register('email')} className="mt-2 h-11 w-full rounded-xl border border-slate-200 px-3 dark:border-white/10 dark:bg-white/5" />
            {errors.email && <span className="mt-1 block text-xs text-red-600">{errors.email.message}</span>}
          </label>
          <label className="block text-sm font-bold">Password
            <input type="password" {...register('password')} className="mt-2 h-11 w-full rounded-xl border border-slate-200 px-3 dark:border-white/10 dark:bg-white/5" />
            {errors.password && <span className="mt-1 block text-xs text-red-600">{errors.password.message}</span>}
          </label>
          <Button type="submit" className="w-full" isLoading={submitting}>Create account</Button>
        </form>
        <p className="mt-5 text-center text-sm text-slate-500">
          Already have an account? <Link to="/login" className="font-bold text-[#267a67]">Sign in</Link>
        </p>
      </Card>
    </main>
  )
}
