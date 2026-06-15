"use client"
import { useState, FormEvent } from "react"
import { useRouter } from "next/navigation"
import { Shield, Eye, EyeOff, AlertCircle, Loader2 } from "lucide-react"
import { authAPI, setToken } from "@/lib/api"

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = useState("admin@sentinel.ai")
  const [password, setPassword] = useState("sentinel123")
  const [show, setShow] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [seeding, setSeeding] = useState(false)
  const [seedMsg, setSeedMsg] = useState("")

  async function handleSubmit(e: FormEvent) {
    e.preventDefault(); setLoading(true); setError("")
    try {
      const data = await authAPI.login(email, password)
      setToken(data.access_token)
      localStorage.setItem("sentinel_user", JSON.stringify(data.user))
      router.push("/dashboard")
    } catch (e: unknown) { setError(e instanceof Error ? e.message : "Login failed") }
    finally { setLoading(false) }
  }

  async function handleSeed() {
    setSeeding(true); setSeedMsg("")
    try { await authAPI.seedAdmin(); setSeedMsg("✓ Admin account created! Use admin@sentinel.ai / sentinel123") }
    catch (e: unknown) { setSeedMsg(e instanceof Error ? e.message : "Already exists — try logging in") }
    finally { setSeeding(false) }
  }

  return (
    <div className="min-h-screen bg-background grid-bg flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-blue-500/10 border border-blue-500/20 mb-4">
            <Shield className="w-8 h-8 text-blue-400" />
          </div>
          <h1 className="text-3xl font-bold text-white tracking-tight">SENTINEL</h1>
          <p className="text-muted-foreground mt-1 text-sm">AI Governance Platform</p>
        </div>
        <div className="bg-card border border-border rounded-2xl p-8">
          <h2 className="text-xl font-semibold text-white mb-6">Sign in</h2>
          {error && (
            <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 rounded-lg p-3 mb-4 text-red-400 text-sm">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />{error}
            </div>
          )}
          {seedMsg && (
            <div className="bg-green-500/10 border border-green-500/20 rounded-lg p-3 mb-4 text-green-400 text-sm">{seedMsg}</div>
          )}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-muted-foreground mb-1.5">Email</label>
              <input type="email" value={email} onChange={e=>setEmail(e.target.value)} required
                className="w-full px-4 py-2.5 bg-secondary border border-border rounded-lg text-white placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-blue-500/50"
                placeholder="admin@sentinel.ai" />
            </div>
            <div>
              <label className="block text-sm font-medium text-muted-foreground mb-1.5">Password</label>
              <div className="relative">
                <input type={show?"text":"password"} value={password} onChange={e=>setPassword(e.target.value)} required
                  className="w-full px-4 py-2.5 bg-secondary border border-border rounded-lg text-white placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-blue-500/50 pr-10"
                  placeholder="••••••••" />
                <button type="button" onClick={()=>setShow(!show)} className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-white">
                  {show ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>
            <button type="submit" disabled={loading}
              className="w-full py-2.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-semibold rounded-lg transition-colors flex items-center justify-center gap-2">
              {loading ? <><Loader2 className="w-4 h-4 animate-spin" />Signing in...</> : "Sign In"}
            </button>
          </form>
          <div className="mt-4 pt-4 border-t border-border">
            <p className="text-xs text-muted-foreground mb-2">First time? Create the admin account:</p>
            <button onClick={handleSeed} disabled={seeding}
              className="w-full py-2 bg-secondary hover:bg-accent border border-border text-muted-foreground hover:text-white text-sm rounded-lg transition-colors flex items-center justify-center gap-2">
              {seeding ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
              Create Admin Account
            </button>
          </div>
        </div>
        <p className="text-center text-xs text-blue-400/60 mt-4">Demo: admin@sentinel.ai / sentinel123</p>
      </div>
    </div>
  )
}
