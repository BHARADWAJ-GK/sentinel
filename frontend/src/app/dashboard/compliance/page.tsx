"use client"
import { useEffect, useState } from "react"
import { CheckCircle, XCircle, AlertCircle, RefreshCw, Shield } from "lucide-react"
import { governanceAPI } from "@/lib/api"
import { ComplianceReport } from "@/types"
import { cn, complianceColor } from "@/lib/utils"

export default function CompliancePage() {
  const [fw, setFw] = useState("EU_AI_ACT")
  const [days, setDays] = useState(30)
  const [report, setReport] = useState<ComplianceReport|null>(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    try { setReport(await governanceAPI.getComplianceReport(fw, days)) }
    catch(e){console.error(e)} finally{setLoading(false)}
  }

  useEffect(()=>{load()},[fw,days])

  const si = (s:string) => s==="compliant"?<CheckCircle className="w-4 h-4 text-green-400"/>:s==="non-compliant"?<XCircle className="w-4 h-4 text-red-400"/>:<AlertCircle className="w-4 h-4 text-yellow-400"/>
  const riskBg = (l:string) => ({low:"bg-green-500/10 text-green-400 border-green-500/20",medium:"bg-yellow-500/10 text-yellow-400 border-yellow-500/20",high:"bg-red-500/10 text-red-400 border-red-500/20"}[l]||"bg-gray-500/10 text-gray-400")

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div><h1 className="text-2xl font-bold text-white">Compliance Reports</h1><p className="text-muted-foreground text-sm mt-1">EU AI Act · NIST AI RMF · SOC 2 automated reporting</p></div>
        <div className="flex gap-2">
          <select value={fw} onChange={e=>setFw(e.target.value)} className="px-3 py-2 bg-secondary border border-border rounded-lg text-sm text-white focus:outline-none">
            {["EU_AI_ACT","NIST_AI_RMF","SOC2"].map(f=><option key={f} value={f}>{f.replace(/_/g," ")}</option>)}
          </select>
          <select value={days} onChange={e=>setDays(Number(e.target.value))} className="px-3 py-2 bg-secondary border border-border rounded-lg text-sm text-white focus:outline-none">
            <option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={90}>Last 90 days</option>
          </select>
          <button onClick={load} className="flex items-center gap-2 px-3 py-2 text-xs bg-secondary border border-border text-muted-foreground hover:text-white rounded-lg"><RefreshCw className={cn("w-3 h-3",loading&&"animate-spin")}/></button>
        </div>
      </div>

      {loading?<div className="flex items-center justify-center h-64 text-muted-foreground text-sm"><RefreshCw className="w-5 h-5 animate-spin mr-2"/>Generating report...</div>
      :report&&(
        <div className="space-y-6">
          <div className="bg-card border border-border rounded-2xl p-8 text-center">
            <div className={cn("text-6xl font-black mb-2",complianceColor(report.compliance_score))}>{report.compliance_score}%</div>
            <div className="text-white font-semibold text-lg">{report.framework_details?.name}</div>
            <div className="text-muted-foreground text-sm mt-1">{report.total_ai_operations} operations · {report.period_days}-day period</div>
            <div className="flex justify-center gap-8 mt-6">
              {[{l:"Framework Violations",v:report.framework_violations,c:"text-red-400"},{l:"Critical Events",v:report.critical_violations,c:"text-orange-400"},{l:"PII Incidents",v:report.pii_incidents,c:"text-yellow-400"}].map(m=>(
                <div key={m.l} className="text-center"><div className={cn("text-2xl font-bold",m.c)}>{m.v}</div><div className="text-xs text-muted-foreground">{m.l}</div></div>
              ))}
            </div>
            <div className="mt-4"><span className={cn("inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-sm font-medium capitalize",riskBg(report.risk_level))}><Shield className="w-3.5 h-3.5"/>{report.risk_level} Risk</span></div>
          </div>

          <div className="bg-card border border-border rounded-xl overflow-hidden">
            <div className="px-5 py-4 border-b border-border"><h3 className="font-semibold text-white">Article Compliance Status</h3></div>
            <div className="divide-y divide-border">
              {report.framework_details?.articles?.map(a=>(
                <div key={a.id} className="flex items-center gap-4 px-5 py-4">
                  {si(a.status)}
                  <div className="flex-1"><div className="text-sm font-medium text-white">{a.id} — {a.title}</div></div>
                  <span className={cn("text-xs capitalize px-2 py-0.5 rounded-full",a.status==="compliant"?"text-green-400 bg-green-500/10":a.status==="non-compliant"?"text-red-400 bg-red-500/10":"text-yellow-400 bg-yellow-500/10")}>{a.status.replace(/-/g," ")}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-card border border-border rounded-xl p-5">
            <h3 className="font-semibold text-white mb-4">Recommendations</h3>
            <div className="space-y-2">
              {report.recommendations.map((r,i)=><div key={i} className="flex items-start gap-2 text-sm text-muted-foreground"><span className="text-blue-400 mt-0.5">→</span>{r}</div>)}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
