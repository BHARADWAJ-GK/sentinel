"use client"
import { useEffect, useState, useCallback } from "react"
import { Activity, RefreshCw, ChevronDown, ChevronUp } from "lucide-react"
import { agentsAPI } from "@/lib/api"
import { LLMTrace } from "@/types"
import { cn, severityBg, formatRelativeTime } from "@/lib/utils"

export default function TracesPage() {
  const [traces, setTraces] = useState<LLMTrace[]>([])
  const [total, setTotal] = useState(0)
  const [stats, setStats] = useState<Record<string,number>>({})
  const [loading, setLoading] = useState(true)
  const [expanded, setExpanded] = useState<string|null>(null)
  const [detail, setDetail] = useState<Record<string,unknown>|null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [td, sd] = await Promise.allSettled([agentsAPI.listTraces(100), agentsAPI.getStats()])
      if (td.status==="fulfilled") { const d = td.value as {traces:LLMTrace[];total:number}; setTraces(d.traces); setTotal(d.total) }
      if (sd.status==="fulfilled") setStats(sd.value as Record<string,number>)
    } catch(e){console.error(e)} finally{setLoading(false)}
  },[])

  useEffect(()=>{load()},[load])

  async function toggleTrace(id: string) {
    if (expanded===id) { setExpanded(null); setDetail(null); return }
    setExpanded(id)
    try { setDetail(await agentsAPI.getTrace(id) as Record<string,unknown>) } catch(e){console.error(e)}
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-white">LLM Traces</h1><p className="text-muted-foreground text-sm mt-1">{total} total execution traces</p></div>
        <button onClick={load} className="flex items-center gap-2 px-3 py-2 text-xs bg-secondary border border-border text-muted-foreground hover:text-white rounded-lg"><RefreshCw className={cn("w-3 h-3",loading&&"animate-spin")}/>Refresh</button>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[{l:"Total Traces",v:stats.total_traces??0,c:"text-blue-400"},{l:"Violations",v:stats.total_violations??0,c:"text-red-400"},{l:"PII Detections",v:stats.pii_detections??0,c:"text-yellow-400"},{l:"Avg Latency",v:`${stats.avg_latency_ms??0}ms`,c:"text-green-400"}].map(s=>(
          <div key={s.l} className="bg-card border border-border rounded-xl p-4"><div className={cn("text-2xl font-bold",s.c)}>{s.v}</div><div className="text-xs text-muted-foreground mt-1">{s.l}</div></div>
        ))}
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-border bg-secondary/20 grid grid-cols-12 gap-2 text-xs font-medium text-muted-foreground">
          <span className="col-span-1">Status</span><span className="col-span-2">Agent</span><span className="col-span-2">Model</span>
          <span className="col-span-2">Latency</span><span className="col-span-2">RAG</span><span className="col-span-2">Time</span><span className="col-span-1">+</span>
        </div>
        {loading ? <div className="p-8 text-center text-muted-foreground text-sm">Loading traces...</div>
        : traces.length===0 ? <div className="p-8 text-center text-muted-foreground text-sm">No traces yet. Run a query to generate traces.</div>
        : <div className="divide-y divide-border">
          {traces.map(t=>(
            <div key={t.id}>
              <div className="grid grid-cols-12 gap-2 px-5 py-3 hover:bg-secondary/30 transition-colors cursor-pointer items-center" onClick={()=>toggleTrace(t.id)}>
                <div className="col-span-1 flex items-center gap-1">
                  <div className={cn("w-2 h-2 rounded-full",t.governance_passed?"bg-green-400":"bg-red-400")}/>
                  {t.pii_detected&&<span className={cn("text-[9px] px-0.5 rounded border",severityBg("high"))}>P</span>}
                  {t.injection_detected&&<span className={cn("text-[9px] px-0.5 rounded border",severityBg("critical"))}>I</span>}
                </div>
                <div className="col-span-2 text-xs text-white truncate">{t.agent_name}</div>
                <div className="col-span-2 text-xs text-muted-foreground truncate">{t.model_name}</div>
                <div className="col-span-2 text-xs text-white">{t.latency_ms?`${t.latency_ms.toFixed(0)}ms`:"—"}</div>
                <div className="col-span-2 text-xs text-muted-foreground">{t.rag_relevance_score!=null?`${(t.rag_relevance_score*100).toFixed(0)}%`:"—"}</div>
                <div className="col-span-2 text-xs text-muted-foreground">{formatRelativeTime(t.created_at)}</div>
                <div className="col-span-1 text-muted-foreground">{expanded===t.id?<ChevronUp className="w-3 h-3"/>:<ChevronDown className="w-3 h-3"/>}</div>
              </div>
              {expanded===t.id&&detail&&(
                <div className="px-5 py-4 bg-secondary/10 border-t border-border space-y-3">
                  {(() => { const d = detail as {trace?:LLMTrace&{prompt_text?:string;response_text?:string}; violations?:unknown[]}; return (
                    <div className="grid grid-cols-2 gap-4">
                      {d.trace?.prompt_text&&<div><div className="text-[10px] text-muted-foreground uppercase tracking-wider mb-1">Prompt</div><div className="text-xs text-white bg-card rounded-lg p-3 font-mono whitespace-pre-wrap max-h-32 overflow-y-auto">{d.trace.prompt_text}</div></div>}
                      {d.trace?.response_text&&<div><div className="text-[10px] text-muted-foreground uppercase tracking-wider mb-1">Response</div><div className="text-xs text-white bg-card rounded-lg p-3 font-mono whitespace-pre-wrap max-h-32 overflow-y-auto">{d.trace.response_text}</div></div>}
                    </div>
                  )})()}
                </div>
              )}
            </div>
          ))}
        </div>}
      </div>
    </div>
  )
}
