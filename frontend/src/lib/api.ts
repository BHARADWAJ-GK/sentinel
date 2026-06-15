const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export const getToken = () => typeof window !== "undefined" ? localStorage.getItem("sentinel_token") : null
export const setToken = (t: string) => localStorage.setItem("sentinel_token", t)
export const clearToken = () => { localStorage.removeItem("sentinel_token"); localStorage.removeItem("sentinel_user") }

async function req<T>(path: string, opts: RequestInit & { auth?: boolean } = {}): Promise<T> {
  const { auth = true, ...rest } = opts
  const headers: Record<string,string> = { "Content-Type": "application/json", ...(rest.headers as Record<string,string> || {}) }
  if (auth) { const t = getToken(); if (t) headers["Authorization"] = `Bearer ${t}` }
  const res = await fetch(`${API}${path}`, { ...rest, headers })
  if (res.status === 401) { clearToken(); if (typeof window !== "undefined") window.location.href = "/login"; throw new Error("Unauthorized") }
  if (!res.ok) { const e = await res.json().catch(() => ({ detail: res.statusText })); throw new Error(e.detail || e.error || `HTTP ${res.status}`) }
  if (res.status === 204) return {} as T
  return res.json()
}

export const authAPI = {
  login: async (email: string, password: string) => {
    const res = await fetch(`${API}/v1/auth/login`, { method:"POST", headers:{"Content-Type":"application/x-www-form-urlencoded"}, body: new URLSearchParams({username:email, password}).toString() })
    if (!res.ok) { const e = await res.json().catch(()=>({})); throw new Error(e.detail||"Login failed") }
    return res.json()
  },
  seedAdmin: () => req("/v1/auth/seed-admin", { method:"POST", auth:false }),
  getMe: () => req("/v1/auth/me"),
}

export const agentsAPI = {
  runWorkflow: (query: string, sessionId?: string) => req<import("@/types").WorkflowResponse>("/v1/agents/run", { method:"POST", body:JSON.stringify({query, session_id:sessionId}) }),
  listTraces: (limit=50, offset=0) => req(`/v1/agents/traces?limit=${limit}&offset=${offset}`),
  getTrace: (id: string) => req(`/v1/agents/traces/${id}`),
  getStats: () => req("/v1/agents/stats"),
}

export const governanceAPI = {
  listViolations: (p: Record<string,unknown> = {}) => { const q = new URLSearchParams(Object.fromEntries(Object.entries(p).filter(([,v])=>v!==undefined).map(([k,v])=>[k,String(v)]))); return req(`/v1/governance/violations?${q}`) },
  getViolationSummary: (days=30) => req<import("@/types").ViolationSummary>(`/v1/governance/violations/summary?days=${days}`),
  reviewViolation: (id: string, notes: string, action?: string) => req(`/v1/governance/violations/${id}/review`, { method:"PUT", body:JSON.stringify({review_notes:notes, remediation_action:action}) }),
  getComplianceReport: (framework="EU_AI_ACT", days=30) => req<import("@/types").ComplianceReport>(`/v1/governance/compliance/report?framework=${framework}&days=${days}`),
  getAuditLogs: (limit=100) => req(`/v1/governance/audit-logs?limit=${limit}`),
}

export const observabilityAPI = {
  getOverviewMetrics: () => req<import("@/types").OverviewMetrics>("/v1/observability/metrics/overview"),
  getSystemHealth: () => req<import("@/types").SystemHealth>("/v1/observability/health"),
  getRecentTraces: (limit=20) => req<import("@/types").LLMTrace[]>(`/v1/observability/traces/recent?limit=${limit}`),
}

export const ragAPI = {
  query: (query: string, topK=5) => req("/v1/rag/query", { method:"POST", body:JSON.stringify({query, top_k:topK}) }),
  addDocuments: (docs: {content:string; source:string}[]) => req("/v1/rag/documents", { method:"POST", body:JSON.stringify(docs) }),
  seedDemo: () => req("/v1/rag/demo/seed", { method:"POST" }),
  getStats: () => req("/v1/rag/stats"),
}
