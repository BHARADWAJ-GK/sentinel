"use client"
import { useEffect, useState } from "react"
import { Eye, ExternalLink, RefreshCw, Activity } from "lucide-react"
import { observabilityAPI } from "@/lib/api"
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Cell } from "recharts"
import { LLMTrace } from "@/types"
import { cn, formatRelativeTime } from "@/lib/utils"

const TT = { background:"hsl(222 47% 10%)", border:"1px solid hsl(222 47% 18%)", borderRadius:"8px", fontSize:"11px" }

export default function ObservabilityPage() {
  const [traces, setTraces] = useState<LLMTrace[]>([])
  const [metrics, setMetrics] = useState<Record<string,number>>({})
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    try {
      const [t,m] = await Promise.allSettled([observabilityAPI.getRecentTraces(50), observabilityAPI.getOverviewMetrics()])
      if (t.status==="fulfilled") setTraces(t.value)
      if (m.status==="fulfilled") setMetrics(m.value as unknown as Record<string,number>)
    } catch(e){console.error(e)} finally{setLoading(false)}
  }
  useEffect(()=>{load(); const iv=setInterval(load,20000); return()=>clearInterval(iv)},[])

  const latencyData = traces.slice().reverse().map((t,i)=>({i, latency:t.latency_ms||0}))
  const statusData = [
    {name:"Passed",value:traces.filter(t=>t.governance_passed).length,fill:"#22c55e"},
    {name:"Blocked",value:traces.filter(t=>!t.governance_passed).length,fill:"#ef4444"},
    {name:"PII",value:traces.filter(t=>t.pii_detected).length,fill:"#eab308"},
    {name:"Injection",value:traces.filter(t=>t.injection_detected).length,fill:"#f97316"},
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-white">Observability</h1><p className="text-muted-foreground text-sm mt-1">OpenTelemetry · Prometheus · Grafana · Jaeger</p></div>
        <button onClick={load} className="flex items-center gap-2 px-3 py-2 text-xs bg-secondary border border-border text-muted-foreground hover:text-white rounded-lg"><RefreshCw className={cn("w-3 h-3",loading&&"animate-spin")}/>Refresh</button>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[{name:"Grafana",url:"http://localhost:3001",desc:"Dashboards & alerts",c:"text-orange-400 bg-orange-500/10 border-orange-500/20"},
          {name:"Jaeger",url:"http://localhost:16686",desc:"Distributed traces",c:"text-blue-400 bg-blue-500/10 border-blue-500/20"},
          {name:"Prometheus",url:"http://localhost:9090",desc:"Metrics queries",c:"text-red-400 bg-red-500/10 border-red-500/20"},
          {name:"RabbitMQ",url:"http://localhost:15672",desc:"Message queue UI",c:"text-green-400 bg-green-500/10 border-green-500/20"}
        ].map(tool=>(
          <a key={tool.name} href={tool.url} target="_blank" rel="noopener noreferrer" className={cn("flex items-center justify-between p-4 rounded-xl border hover:opacity-80 transition-opacity",tool.c)}>
            <div><div className="font-semibold text-sm">{tool.name}</div><div className="text-[10px] opacity-70">{tool.desc}</div></div>
            <ExternalLink className="w-4 h-4 opacity-60"/>
          </a>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4"><Activity className="w-4 h-4 text-blue-400"/><h3 className="font-semibold text-white text-sm">Latency Timeline</h3></div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={latencyData}>
              <defs><linearGradient id="lg" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/><stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/></linearGradient></defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)"/>
              <XAxis dataKey="i" hide/><YAxis stroke="#6b7280" tick={{fontSize:10}} unit="ms"/>
              <Tooltip contentStyle={TT} formatter={(v:number)=>[`${v.toFixed(0)}ms`,"Latency"]}/>
              <Area type="monotone" dataKey="latency" stroke="#3b82f6" fill="url(#lg)" strokeWidth={2} dot={false}/>
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4"><Eye className="w-4 h-4 text-green-400"/><h3 className="font-semibold text-white text-sm">Governance Outcomes</h3></div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={statusData} barSize={32}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false}/>
              <XAxis dataKey="name" stroke="#6b7280" tick={{fontSize:11}}/><YAxis stroke="#6b7280" tick={{fontSize:10}}/>
              <Tooltip contentStyle={TT}/>
              <Bar dataKey="value" radius={[4,4,0,0]}>{statusData.map((d,i)=><Cell key={i} fill={d.fill}/>)}</Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="font-semibold text-white mb-4">Key Metrics (24h)</h3>
        <div className="space-y-3">
          {[{l:"LLM Calls",v:metrics.llm_calls_24h??0,max:1000,c:"bg-blue-500"},
            {l:"Violations",v:metrics.violations_24h??0,max:100,c:"bg-red-500"},
            {l:"PII Detections",v:metrics.pii_detections_24h??0,max:50,c:"bg-yellow-500"},
            {l:"Blocked Requests",v:metrics.blocked_requests_24h??0,max:50,c:"bg-orange-500"}].map(m=>(
            <div key={m.l}>
              <div className="flex justify-between text-xs mb-1"><span className="text-muted-foreground">{m.l}</span><span className="text-white font-medium">{m.v}</span></div>
              <div className="w-full bg-secondary rounded-full h-1.5"><div className={cn("h-1.5 rounded-full transition-all",m.c)} style={{width:`${Math.min(100,(m.v/m.max)*100)}%`}}/></div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
