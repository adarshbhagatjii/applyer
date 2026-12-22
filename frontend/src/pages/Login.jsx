import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { BriefcaseBusiness, LockKeyhole } from 'lucide-react'
import { login } from '../api/auth'
import { useAuth } from '../context/auth-context'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import { getApiErrorMessage } from '../lib/errors'
import { notifyError } from '../lib/notifications'

const schema = z.object({
  email: z.string().trim().email('Enter a valid email'),
  password: z.string().min(1, 'Password is required'),
})

export default function Login() {
  const { isAuthenticated, setSession } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [submitting, setSubmitting] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
  })

  if (isAuthenticated) return <Navigate to="/dashboard" replace />

  const submit = async (values) => {
    setSubmitting(true)
    try {
      const session = await login(values)
      setSession(session)
      navigate(location.state?.from && location.state.from !== '/login' ? location.state.from : '/dashboard', { replace: true })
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
        <h1 className="mt-8 text-2xl font-black text-ink-900 dark:text-white">Welcome back</h1>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">Sign in to continue to your profile.</p>
        <form className="mt-6 space-y-4" onSubmit={handleSubmit(submit)} noValidate>
          <label className="block text-sm font-bold">Email
            <input type="email" {...register('email')} className="mt-2 h-11 w-full rounded-xl border border-slate-200 px-3 dark:border-white/10 dark:bg-white/5" />
            {errors.email && <span className="mt-1 block text-xs text-red-600">{errors.email.message}</span>}
          </label>
          <label className="block text-sm font-bold">Password
            <div className="relative mt-2">
              <LockKeyhole size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input type="password" {...register('password')} className="h-11 w-full rounded-xl border border-slate-200 pl-9 pr-3 dark:border-white/10 dark:bg-white/5" />
            </div>
            {errors.password && <span className="mt-1 block text-xs text-red-600">{errors.password.message}</span>}
          </label>
          <Button type="submit" className="w-full" isLoading={submitting}>Sign in</Button>
        </form>
        <p className="mt-5 text-center text-sm text-slate-500">
          New here? <Link to="/signup" className="font-bold text-[#267a67]">Create an account</Link>
        </p>
      </Card>
    </main>
  )
}
