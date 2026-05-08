import { useState, FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useAuthStore } from '@/hooks/useAuth'
import { Brain, Eye, EyeOff, Loader2, AlertCircle, CheckCircle2 } from 'lucide-react'

export default function RegisterPage() {
  const { register, isLoading, error, clearError } = useAuthStore()
  const [form, setForm] = useState({ email: '', password: '', fullName: '', organisation: '' })
  const [showPw, setShowPw] = useState(false)
  const [success, setSuccess] = useState(false)

  const pwChecks = {
    length: form.password.length >= 8,
    upper: /[A-Z]/.test(form.password),
    digit: /[0-9]/.test(form.password),
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    clearError()
    try {
      await register(form.email, form.password, form.fullName, form.organisation || undefined)
      setSuccess(true)
    } catch {
      // error handled in store
    }
  }

  const set = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [field]: e.target.value }))

  return (
    <div className="min-h-screen bg-gradient-to-br from-navy-900 via-navy-700 to-accent-600 flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="w-14 h-14 bg-white/10 backdrop-blur rounded-2xl flex items-center justify-center mx-auto mb-4 border border-white/20">
            <Brain size={28} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">Create account</h1>
          <p className="text-sm text-white/60 mt-1">Set up your DocIntelligence workspace</p>
        </div>

        <div className="card p-6">
          {error && (
            <div className="flex items-start gap-2.5 p-3 bg-red-50 border border-red-100 rounded-lg mb-4 animate-fade-in">
              <AlertCircle size={15} className="text-red-500 mt-0.5 flex-shrink-0" />
              <p className="text-xs text-red-600">{error}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 gap-4">
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1.5">Full name</label>
                <input className="input-field" placeholder="Jane Smith" value={form.fullName}
                  onChange={set('fullName')} required autoFocus />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1.5">Email address</label>
                <input type="email" className="input-field" placeholder="jane@company.com"
                  value={form.email} onChange={set('email')} required />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1.5">Organisation <span className="text-gray-400">(optional)</span></label>
                <input className="input-field" placeholder="Acme Corp" value={form.organisation} onChange={set('organisation')} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1.5">Password</label>
                <div className="relative">
                  <input type={showPw ? 'text' : 'password'} className="input-field pr-10"
                    placeholder="Min 8 chars" value={form.password} onChange={set('password')} required />
                  <button type="button" onClick={() => setShowPw(!showPw)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                    {showPw ? <EyeOff size={15} /> : <Eye size={15} />}
                  </button>
                </div>
                {form.password && (
                  <div className="mt-2 space-y-1">
                    {[
                      { ok: pwChecks.length, label: 'At least 8 characters' },
                      { ok: pwChecks.upper, label: 'One uppercase letter' },
                      { ok: pwChecks.digit, label: 'One number' },
                    ].map(({ ok, label }) => (
                      <div key={label} className="flex items-center gap-1.5">
                        <CheckCircle2 size={11} className={ok ? 'text-green-500' : 'text-gray-300'} />
                        <span className={`text-[11px] ${ok ? 'text-green-600' : 'text-gray-400'}`}>{label}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <button
              type="submit"
              className="btn-primary w-full flex items-center justify-center gap-2 py-2.5"
              disabled={isLoading || !Object.values(pwChecks).every(Boolean)}
            >
              {isLoading ? <><Loader2 size={15} className="animate-spin" /> Creating account…</> : 'Create account'}
            </button>
          </form>

          <p className="text-center text-xs text-gray-500 mt-4">
            Already have an account?{' '}
            <Link to="/login" className="text-navy-600 font-medium hover:underline">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  )
}
