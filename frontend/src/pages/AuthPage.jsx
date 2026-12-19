import { useState } from 'react'
import { apiRequest } from '../api/client'

function AuthPage({ onAuthenticated }) {
  const [mode, setMode] = useState('signin')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  const isSignUp = mode === 'signup'

  function changeMode(nextMode) {
    setMode(nextMode)
    setNotice('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setBusy(true)
    setNotice('')
    const formData = new FormData(event.currentTarget)
    const payload = {
      email: formData.get('email'),
      password: formData.get('password'),
    }
    if (isSignUp) payload.name = formData.get('name')

    try {
      const response = await apiRequest(`/auth/${isSignUp ? 'register' : 'login'}`, {
        method: 'POST',
        body: JSON.stringify(payload),
      })
      onAuthenticated(response.access_token)
    } catch (requestError) {
      setNotice(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#f7f8fc] px-4 py-8 text-slate-900 sm:px-8">
      <div className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-6xl items-center">
        <div className="grid w-full overflow-hidden rounded-[2rem] border border-slate-200 bg-white shadow-xl shadow-indigo-950/5 lg:min-h-[680px] lg:grid-cols-[1.05fr_0.95fr]">
          <section className="relative hidden overflow-hidden bg-[#17152f] p-12 text-white lg:flex lg:flex-col lg:justify-between">
            <div className="absolute -right-24 -top-20 size-96 rounded-full bg-indigo-500/30 blur-3xl" />
            <div className="absolute -bottom-36 -left-20 size-96 rounded-full bg-fuchsia-500/20 blur-3xl" />
            <div className="relative">
              <a href="/" className="inline-flex items-center gap-3 text-white no-underline">
                <span className="grid size-11 place-items-center rounded-2xl bg-white/10 text-lg font-bold ring-1 ring-white/15">M</span>
                <span className="text-xl font-semibold tracking-tight">Memora</span>
              </a>
            </div>
            <div className="relative max-w-md">
              <div className="mb-6 grid size-14 place-items-center rounded-2xl bg-white/10 text-2xl text-indigo-200 ring-1 ring-white/15">✦</div>
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-indigo-200">A little more human</p>
              <h1 className="mt-4 text-4xl font-semibold leading-tight tracking-tight">Every conversation deserves to be remembered.</h1>
              <p className="mt-5 text-base leading-7 text-indigo-100/70">A thoughtful support workspace for the moments that matter and the details that make every reply personal.</p>
            </div>
            <p className="relative text-xs text-indigo-100/50">Your conversations, all in one place.</p>
          </section>

          <section className="flex items-center justify-center px-6 py-10 sm:px-12 lg:px-14">
            <div className="w-full max-w-sm">
              <a href="/" className="mb-10 inline-flex items-center gap-2 text-lg font-bold tracking-tight text-slate-900 no-underline lg:hidden">
                <span className="grid size-9 place-items-center rounded-xl bg-indigo-600 text-sm text-white">M</span>
                Memora
              </a>

              <div>
                <p className="text-sm font-semibold text-indigo-600">{isSignUp ? 'GET STARTED' : 'WELCOME BACK'}</p>
                <h2 className="mt-2 text-3xl font-semibold tracking-tight">{isSignUp ? 'Create your account' : 'Sign in to Memora'}</h2>
                <p className="mt-2 text-sm leading-6 text-slate-500">
                  {isSignUp ? 'Create an account to keep your workspace close.' : 'Enter your details to continue to your workspace.'}
                </p>
              </div>

              <div className="mt-8 grid grid-cols-2 rounded-xl bg-slate-100 p-1" role="tablist" aria-label="Account options">
                <button type="button" role="tab" aria-selected={!isSignUp} onClick={() => changeMode('signin')} className={`rounded-lg px-3 py-2.5 text-sm font-semibold transition ${!isSignUp ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-800'}`}>
                  Sign in
                </button>
                <button type="button" role="tab" aria-selected={isSignUp} onClick={() => changeMode('signup')} className={`rounded-lg px-3 py-2.5 text-sm font-semibold transition ${isSignUp ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-800'}`}>
                  Create account
                </button>
              </div>

              <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
                {isSignUp && (
                  <label className="block text-sm font-medium text-slate-700">
                    Full name
                    <input required name="name" autoComplete="name" maxLength={120} className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50" placeholder="Alex Morgan" />
                  </label>
                )}
                <label className="block text-sm font-medium text-slate-700">
                  Email address
                  <input required name="email" type="email" autoComplete="email" maxLength={254} className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50" placeholder="you@example.com" />
                </label>
                <label className="block text-sm font-medium text-slate-700">
                  Password
                  <input required name="password" type="password" autoComplete={isSignUp ? 'new-password' : 'current-password'} minLength={isSignUp ? 8 : undefined} className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50" placeholder={isSignUp ? 'At least 8 characters' : 'Enter your password'} />
                </label>

                {notice && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-sm leading-5 text-rose-700">{notice}</p>}

                <button disabled={busy} type="submit" className="w-full rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-200 transition hover:bg-indigo-700 focus:outline-none focus:ring-4 focus:ring-indigo-100 disabled:cursor-wait disabled:opacity-60">
                  {busy ? 'Please wait…' : isSignUp ? 'Create account' : 'Sign in'}
                </button>
              </form>

              <p className="mt-6 text-center text-xs leading-5 text-slate-400">Your workspace is private to your account.</p>
            </div>
          </section>
        </div>
      </div>
    </main>
  )
}

export default AuthPage
