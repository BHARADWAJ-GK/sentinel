"use client"
import { useEffect, useState, useCallback } from "react"
import { Activity, AlertTriangle, Shield, Zap, Lock, RefreshCw, TrendingUp, Eye } from "lucide-react"
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from "recharts"
import { observabilityAPI, governanceAPI } from "@/lib/api"
import { OverviewMetrics, ViolationSummary, LLMTrace } from "@/types"
import { cn, severityBg, formatRelativeTime, complianceColor } from "@/lib/utils"

const PIE_COLORS: Record<string,string> = { critical:"#ef4444", high:"#f97316", medium:"#eab308", low:"#22c55e" }
const TT = { background:"hsl(222 47% 10%)", border:"1px solid hsl(222 47% 18%)", borderRadius:"8px", fontSize:"11px" }

function Card({ title, value, sub, icon:I, color="blue" }: { title:string; value:string|number; sub?:string; icon:React.ElementType; color?:string }) {
  const c: Record<string,string> = { blue:"text-blue-400 bg-blue-500/10 border-blue-500/20", green:"text-green-400 bg-green-500/10 border-green-500/20", red:"text-red-400 bg-red-500/10 border-red-500/20", yellow:"text-yellow-400 bg-yellow-500/10 border-yellow-500/20", purple:"text-purple-400 bg-purple-500/10 border-purple-500/20" }
  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className={cn("p-2 rounded-lg border w-fit mb-3", c[color])}><I className="w-4 h-4" /></div>
      <div className="text-2xl font-bold text-white">{value}</div>
      <div className="text-sm text-muted-foreground mt-0.5">{title}</div>
      {sub && <div className="text-xs text-muted-foreground mt-1">{sub}</div>}
    </div>
  )
}

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<OverviewMetrics|null>(null)
  const [summary, setSummary] = useState<ViolationSummary|null>(null)
  const [traces, setTraces] = useState<LLMTrace[]>([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    try {
      const [m,s,t] = await Promise.allSettled([observabilityAPI.getOverviewMetrics(), governanceAPI.getViolationSummary(7), observabilityAPI.getRecentTraces(15)])
      if (m.status==="fulfilled") setMetrics(m.value)
      if (s.status==="fulfilled") setSummary(s.value)
      if (t.status==="fulfilled") setTraces(t.value)
    } catch(e){console.error(e)} finally { setLoading(false) }
  }, [])

  useEffect(() => { load(); const iv=setInterval(load,30000); return ()=>clearInterval(iv) }, [load])

  if (loading) return <div className="flex items-center justify-center h-64 text-muted-foreground text-sm"><RefreshCw className="w-4 h-4 animate-spin mr-2" />Loading...</div>

  const pieData = summary ? Object.entries(summary.by_severity).map(([k,v])=>({name:k,value:v,color:PIE_COLORS[k]||"#6b7280"})) : []
  const chartData = traces.slice().reverse().map((t,i)=>({i, latency:t.latency_ms||0}))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-white">Governance Overview</h1><p className="text-muted-foreground text-sm mt-1">Real-time AI governance across all agents</p></div>
        <button onClick={load} className="flex items-center gap-2 px-3 py-2 text-xs bg-secondary border border-border text-muted-foreground hover:text-white rounded-lg"><RefreshCw className="w-3 h-3" />Refresh</button>
      </div>

      {metrics && (
        <div className={cn("rounded-xl p-4 border flex items-center gap-4", metrics.compliance_score>=85?"bg-green-500/5 border-green-500/20":metrics.compliance_score>=60?"bg-yellow-500/5 border-yellow-500/20":"bg-red-500/5 border-red-500/20")}>
          <Shield className={cn("w-8 h-8", complianceColor(metrics.compliance_score))} />
          <div><div className={cn("text-3xl font-bold", complianceColor(metrics.compliance_score))}>{metrics.compliance_score}%</div><div className="text-sm text-muted-foreground">Compliance Score</div></div>
          <div className="ml-auto text-right"><div className="text-xs text-muted-foreground">Block Rate</div><div className="text-lg font-bold text-white">{metrics.block_rate_percent}%</div></div>
          <div className="text-right"><div className="text-xs text-muted-foreground">24h Calls</div><div className="text-lg font-bold text-white">{metrics.llm_calls_24h}</div></div>
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card title="LLM Calls (24h)" value={metrics?.llm_calls_24h??0} sub={`${metrics?.total_llm_calls??0} total`} icon={Activity} color="blue" />
        <Card title="Violations (24h)" value={metrics?.violations_24h??0} sub={`${metrics?.critical_violations_7d??0} critical (7d)`} icon={AlertTriangle} color={metrics?.violations_24h?"red":"green"} />
        <Card title="Avg Latency (24h)" value={`${metrics?.avg_latency_ms_24h??0}ms`} icon={Zap} color="yellow" />
        <Card title="PII Detections (24h)" value={metrics?.pii_detections_24h??0} icon={Lock} color="purple" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4"><TrendingUp className="w-4 h-4 text-blue-400" /><h3 className="font-semibold text-white text-sm">LLM Latency (recent calls)</h3></div>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="i" hide /><YAxis stroke="#6b7280" tick={{fontSize:10}} />
              <Tooltip contentStyle={TT} formatter={(v:number)=>[`${v.toFixed(0)}ms`,"Latency"]} />
              <Line type="monotone" dataKey="latency" stroke="#3b82f6" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4"><AlertTriangle className="w-4 h-4 text-orange-400" /><h3 className="font-semibold text-white text-sm">Violations by Severity (7d)</h3></div>
          {pieData.length>0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart><Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={80} dataKey="value">
                {pieData.map((e,i)=><Cell key={i} fill={e.color} />)}
              </Pie><Tooltip contentStyle={TT} /><Legend formatter={v=><span className="text-xs text-muted-foreground capitalize">{v}</span>} /></PieChart>
            </ResponsiveContainer>
          ) : <div className="flex items-center justify-center h-[200px] text-muted-foreground text-sm">No violations in 7 days ✓</div>}
        </div>
      </div>

      <div className="bg-card border border-border rounded-xl">
        <div className="p-5 border-b border-border flex items-center justify-between">
          <div className="flex items-center gap-2"><Eye className="w-4 h-4 text-blue-400" /><h3 className="font-semibold text-white text-sm">Live Activity Feed</h3></div>
          <div className="flex items-center gap-1.5 text-xs text-green-400"><div className="w-1.5 h-1.5 rounded-full bg-green-400 live-dot" />Real-time</div>
        </div>
        <div className="divide-y divide-border">
          {traces.length===0 ? <div className="p-8 text-center text-muted-foreground text-sm">No traces yet. Run a query to see live activity.</div>
          : traces.slice(0,10).map(t=>(
            <div key={t.id} className="flex items-center gap-4 px-5 py-3 hover:bg-secondary/50 transition-colors">
              <div className={cn("w-2 h-2 rounded-full flex-shrink-0", t.governance_passed?"bg-green-400":"bg-red-400")} />
              <div className="flex-1 min-w-0"><div className="text-xs font-medium text-white truncate">{t.agent_name}</div><div className="text-[10px] text-muted-foreground">{t.model_name}</div></div>
              {t.pii_detected && <span className={cn("text-[10px] px-1.5 py-0.5 rounded border", severityBg("high"))}>PII</span>}
              {t.injection_detected && <span className={cn("text-[10px] px-1.5 py-0.5 rounded border", severityBg("critical"))}>INJECT</span>}
              <div className="text-xs text-muted-foreground">{t.latency_ms?`${t.latency_ms.toFixed(0)}ms`:"—"}</div>
              <div className="text-[10px] text-muted-foreground">{formatRelativeTime(t.created_at)}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
