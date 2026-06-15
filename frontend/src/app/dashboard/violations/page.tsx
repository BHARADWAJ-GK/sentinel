"use client"
import { useEffect, useState, useCallback } from "react"
import { AlertTriangle, RefreshCw, CheckCircle } from "lucide-react"
import { governanceAPI } from "@/lib/api"
import { Violation } from "@/types"
import { cn, severityBg, formatRelativeTime, truncate } from "@/lib/utils"

export default function ViolationsPage() {
  const [violations, setViolations] = useState<Violation[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [severity, setSeverity] = useState("")
  const [reviewingId, setReviewingId] = useState<string|null>(null)
  const [notes, setNotes] = useState("")

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const d = await governanceAPI.listViolations({ limit:100, ...(severity?{severity}:{}) }) as {violations:Violation[];total:number}
      setViolations(d.violations); setTotal(d.total)
    } catch(e){console.error(e)} finally{setLoading(false)}
  }, [severity])

  useEffect(()=>{load()},[load])

  async function markReviewed(id: string) {
    if (!notes.trim()) return
    await governanceAPI.reviewViolation(id, notes)
    setReviewingId(null); setNotes(""); load()
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-white">Governance Violations</h1><p className="text-muted-foreground text-sm mt-1">{total} total violations detected</p></div>
        <button onClick={load} className="flex items-center gap-2 px-3 py-2 text-xs bg-secondary border border-border text-muted-foreground hover:text-white rounded-lg"><RefreshCw className={cn("w-3 h-3",loading&&"animate-spin")}/>Refresh</button>
      </div>

      <div className="flex gap-3">
        <select value={severity} onChange={e=>setSeverity(e.target.value)} className="px-3 py-2 bg-secondary border border-border rounded-lg text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500/50">
          <option value="">All Severities</option>
          {["critical","high","medium","low"].map(s=><option key={s} value={s} className="capitalize">{s.charAt(0).toUpperCase()+s.slice(1)}</option>)}
        </select>
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <table className="w-full">
          <thead><tr className="border-b border-border bg-secondary/30">
            <th className="text-left px-4 py-3 text-xs font-medium text-muted-foreground">Severity</th>
            <th className="text-left px-4 py-3 text-xs font-medium text-muted-foreground">Type</th>
            <th className="text-left px-4 py-3 text-xs font-medium text-muted-foreground">Framework</th>
            <th className="text-left px-4 py-3 text-xs font-medium text-muted-foreground">Description</th>
            <th className="text-left px-4 py-3 text-xs font-medium text-muted-foreground">Time</th>
            <th className="text-left px-4 py-3 text-xs font-medium text-muted-foreground">Status</th>
            <th className="px-4 py-3 text-xs font-medium text-muted-foreground">Action</th>
          </tr></thead>
          <tbody className="divide-y divide-border">
            {loading ? <tr><td colSpan={7} className="px-4 py-8 text-center text-muted-foreground text-sm">Loading...</td></tr>
            : violations.length===0 ? <tr><td colSpan={7} className="px-4 py-8 text-center text-muted-foreground text-sm">No violations found ✓</td></tr>
            : violations.map(v=>(
              <>
                <tr key={v.id} className="hover:bg-secondary/30 transition-colors">
                  <td className="px-4 py-3"><span className={cn("text-[10px] px-2 py-0.5 rounded border font-medium capitalize",severityBg(v.severity))}>{v.severity}</span></td>
                  <td className="px-4 py-3 text-xs text-white capitalize">{v.violation_type.replace(/_/g," ")}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{v.framework}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{truncate(v.description,60)}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{formatRelativeTime(v.created_at)}</td>
                  <td className="px-4 py-3">{v.reviewed?<span className="flex items-center gap-1 text-xs text-green-400"><CheckCircle className="w-3 h-3"/>Reviewed</span>:<span className="text-xs text-yellow-400">Pending</span>}</td>
                  <td className="px-4 py-3">{!v.reviewed&&<button onClick={()=>setReviewingId(v.id===reviewingId?null:v.id)} className="text-xs text-blue-400 hover:text-blue-300">Review</button>}</td>
                </tr>
                {reviewingId===v.id&&(
                  <tr key={`${v.id}-r`} className="bg-secondary/20">
                    <td colSpan={7} className="px-4 py-3">
                      <div className="flex gap-3">
                        <input value={notes} onChange={e=>setNotes(e.target.value)} className="flex-1 px-3 py-2 bg-card border border-border rounded-lg text-sm text-white placeholder:text-muted-foreground focus:outline-none" placeholder="Add review notes..." />
                        <button onClick={()=>markReviewed(v.id)} className="px-3 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs rounded-lg">Mark Reviewed</button>
                        <button onClick={()=>setReviewingId(null)} className="px-3 py-2 bg-secondary border border-border text-muted-foreground text-xs rounded-lg">Cancel</button>
                      </div>
                    </td>
                  </tr>
                )}
              </>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
