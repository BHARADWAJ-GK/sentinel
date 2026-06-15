"use client"
import { useEffect, useState } from "react"
import { Server, CheckCircle, XCircle, AlertCircle, RefreshCw, Database, Cpu, Shield } from "lucide-react"
import { observabilityAPI } from "@/lib/api"
import { SystemHealth } from "@/types"
import { cn } from "@/lib/utils"

export default function SystemPage() {
  const [health, setHealth] = useState<SystemHealth|null>(null)
  const [loading, setLoading] = useState(true)
  const [checked, setChecked] = useState<Date|null>(null)

  async function load() {
    setLoading(true)
    try { setHealth(await observabilityAPI.getSystemHealth()); setChecked(new Date()) }
    catch(e){console.error(e)} finally{setLoading(false)}
  }
  useEffect(()=>{load(); const iv=setInterval(load,30000); return()=>clearInterval(iv)},[])

  const si = (s:string) => s==="healthy"?<CheckCircle className="w-5 h-5 text-green-400"/>:s==="unhealthy"||s==="unreachable"?<XCircle className="w-5 h-5 text-red-400"/>:<AlertCircle className="w-5 h-5 text-yellow-400"/>
  const sIcon = (n:string) => n==="postgresql"||n==="chromadb"?<Database className="w-4 h-4"/>:n==="ollama"?<Cpu className="w-4 h-4"/>:n==="opa"?<Shield className="w-4 h-4"/>:<Server className="w-4 h-4"/>
  const services = health?.services ? Object.entries(health.services) : []
  const healthy = services.filter(([,v])=>v.status==="healthy").length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-white">System Health</h1><p className="text-muted-foreground text-sm mt-1">{checked?`Last checked ${checked.toLocaleTimeString()}`:"Checking..."}</p></div>
        <button onClick={load} className="flex items-center gap-2 px-3 py-2 text-xs bg-secondary border border-border text-muted-foreground hover:text-white rounded-lg"><RefreshCw className={cn("w-3 h-3",loading&&"animate-spin")}/>Check Now</button>
      </div>

      {health&&(
        <div className={cn("flex items-center gap-4 p-5 rounded-xl border",health.overall_status==="healthy"?"bg-green-500/5 border-green-500/20":"bg-yellow-500/5 border-yellow-500/20")}>
          {si(health.overall_status)}
          <div><div className="font-semibold text-white capitalize">System {health.overall_status}</div><div className="text-xs text-muted-foreground">{healthy}/{services.length} services operational</div></div>
          <div className="ml-auto text-right"><div className="text-2xl font-bold text-white">{Math.round(healthy/Math.max(services.length,1)*100)}%</div><div className="text-xs text-muted-foreground">Uptime</div></div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {loading&&!health ? Array.from({length:6}).map((_,i)=><div key={i} className="bg-card border border-border rounded-xl p-5 animate-pulse"><div className="h-4 bg-secondary rounded w-1/2 mb-3"/><div className="h-3 bg-secondary rounded w-3/4"/></div>)
        : services.map(([name,data])=>(
          <div key={name} className={cn("bg-card rounded-xl p-5 border",data.status==="healthy"?"border-green-500/20":data.status==="unhealthy"||data.status==="unreachable"?"border-red-500/20":"border-border")}>
            <div className="flex items-start justify-between mb-3">
              <div className={cn("p-2 rounded-lg",data.status==="healthy"?"bg-green-500/10 text-green-400":data.status==="unhealthy"||data.status==="unreachable"?"bg-red-500/10 text-red-400":"bg-yellow-500/10 text-yellow-400")}>
                {sIcon(name)}
              </div>
              {si(data.status)}
            </div>
            <div className="font-medium text-white text-sm capitalize">{name.replace("_"," ")}</div>
            <div className={cn("text-xs mt-1 capitalize",data.status==="healthy"?"text-green-400":"text-red-400")}>{data.status}</div>
            {data.error&&<div className="text-xs text-red-400/70 mt-2 bg-red-500/5 rounded p-2 font-mono">{data.error.slice(0,80)}</div>}
            {data.documents!==undefined&&<div className="text-xs text-muted-foreground mt-2">{data.documents} documents indexed</div>}
            {data.models&&<div className="text-xs text-muted-foreground mt-2">Models: {(data.models as string[]).slice(0,2).join(", ")}</div>}
          </div>
        ))}
      </div>
    </div>
  )
}
