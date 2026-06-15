"use client"
import { useEffect, useState } from "react"
import { Database, Upload, Search, Loader2, CheckCircle, BookOpen } from "lucide-react"
import { ragAPI } from "@/lib/api"

interface RagStats { total_documents:number; collection_name:string }
interface RagChunk { id:string; content:string; source:string; relevance_score:number }
interface QueryResult { chunks:RagChunk[]; quality_metrics:Record<string,number>; total_documents_available:number }

export default function RagPage() {
  const [stats, setStats] = useState<RagStats|null>(null)
  const [query, setQuery] = useState("")
  const [result, setResult] = useState<QueryResult|null>(null)
  const [qLoading, setQLoading] = useState(false)
  const [seedLoading, setSeedLoading] = useState(false)
  const [seedDone, setSeedDone] = useState(false)
  const [docContent, setDocContent] = useState("")
  const [docSource, setDocSource] = useState("")
  const [addLoading, setAddLoading] = useState(false)
  const [addDone, setAddDone] = useState(false)

  const loadStats = async () => { try { setStats(await ragAPI.getStats() as RagStats) } catch(e){console.error(e)} }
  useEffect(()=>{loadStats()},[])

  async function runQuery() {
    if (!query.trim()) return
    setQLoading(true); setResult(null)
    try { setResult(await ragAPI.query(query,5) as QueryResult) } catch(e){console.error(e)} finally{setQLoading(false)}
  }
  async function seedDemo() {
    setSeedLoading(true)
    try { await ragAPI.seedDemo(); setSeedDone(true); await loadStats(); setTimeout(()=>setSeedDone(false),3000) }
    catch(e){console.error(e)} finally{setSeedLoading(false)}
  }
  async function addDoc() {
    if (!docContent.trim()||!docSource.trim()) return
    setAddLoading(true)
    try { await ragAPI.addDocuments([{content:docContent,source:docSource}]); setDocContent(""); setDocSource(""); setAddDone(true); await loadStats(); setTimeout(()=>setAddDone(false),3000) }
    catch(e){console.error(e)} finally{setAddLoading(false)}
  }

  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-bold text-white">Knowledge Base</h1><p className="text-muted-foreground text-sm mt-1">ChromaDB vector store · semantic retrieval · quality-scored RAG pipeline</p></div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-card border border-border rounded-xl p-5"><Database className="w-5 h-5 text-blue-400 mb-3"/><div className="text-3xl font-bold text-white">{stats?.total_documents??0}</div><div className="text-xs text-muted-foreground mt-1">Documents indexed</div></div>
        <div className="bg-card border border-border rounded-xl p-5"><BookOpen className="w-5 h-5 text-purple-400 mb-3"/><div className="text-sm font-medium text-white mt-2">{stats?.collection_name??"—"}</div><div className="text-xs text-muted-foreground mt-1">Collection name</div></div>
        <div className="bg-card border border-border rounded-xl p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-3"><span className="text-xs text-muted-foreground">Load demo governance docs</span>{seedDone&&<CheckCircle className="w-4 h-4 text-green-400"/>}</div>
          <button onClick={seedDemo} disabled={seedLoading} className="w-full py-2 bg-purple-600/20 hover:bg-purple-600/40 border border-purple-500/20 text-purple-400 text-sm rounded-lg transition-colors flex items-center justify-center gap-2">
            {seedLoading?<Loader2 className="w-4 h-4 animate-spin"/>:<Upload className="w-4 h-4"/>}Load Demo Documents
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-card border border-border rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2"><Search className="w-4 h-4 text-blue-400"/><h3 className="font-semibold text-white">Query Knowledge Base</h3></div>
          <textarea value={query} onChange={e=>setQuery(e.target.value)} onKeyDown={e=>e.key==="Enter"&&e.metaKey&&runQuery()}
            className="w-full h-24 px-4 py-3 bg-secondary border border-border rounded-lg text-white text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-blue-500/50 resize-none"
            placeholder="Search for relevant documents..." />
          <button onClick={runQuery} disabled={qLoading||!query.trim()} className="w-full py-2.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white text-sm font-medium rounded-lg flex items-center justify-center gap-2">
            {qLoading?<><Loader2 className="w-4 h-4 animate-spin"/>Searching...</>:<><Search className="w-4 h-4"/>Search</>}
          </button>
          {result&&(
            <div className="space-y-3">
              <div className="flex justify-between text-xs text-muted-foreground"><span>{result.chunks.length} results</span><span>Avg relevance: {((result.quality_metrics?.relevance_score??0)*100).toFixed(0)}%</span></div>
              {result.chunks.map((c,i)=>(
                <div key={i} className="bg-secondary rounded-lg p-3">
                  <div className="flex justify-between mb-1"><span className="text-[10px] text-muted-foreground">{c.source}</span><span className="text-[10px] text-blue-400">{(c.relevance_score*100).toFixed(0)}%</span></div>
                  <div className="w-full bg-card rounded-full h-1 mb-2"><div className="bg-blue-500 h-1 rounded-full" style={{width:`${(c.relevance_score*100).toFixed(0)}%`}}/></div>
                  <p className="text-xs text-muted-foreground line-clamp-3">{c.content}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-card border border-border rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between"><div className="flex items-center gap-2"><Upload className="w-4 h-4 text-green-400"/><h3 className="font-semibold text-white">Add Document</h3></div>{addDone&&<CheckCircle className="w-4 h-4 text-green-400"/>}</div>
          <div>
            <label className="block text-xs text-muted-foreground mb-1.5">Source Name</label>
            <input value={docSource} onChange={e=>setDocSource(e.target.value)} className="w-full px-3 py-2 bg-secondary border border-border rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50" placeholder="e.g. policy_doc.pdf"/>
          </div>
          <div>
            <label className="block text-xs text-muted-foreground mb-1.5">Content</label>
            <textarea value={docContent} onChange={e=>setDocContent(e.target.value)} className="w-full h-32 px-3 py-2 bg-secondary border border-border rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50 resize-none" placeholder="Paste document content here..."/>
          </div>
          <button onClick={addDoc} disabled={addLoading||!docContent.trim()||!docSource.trim()} className="w-full py-2.5 bg-green-600/20 hover:bg-green-600/40 border border-green-500/20 disabled:opacity-40 text-green-400 text-sm font-medium rounded-lg flex items-center justify-center gap-2">
            {addLoading?<Loader2 className="w-4 h-4 animate-spin"/>:<Upload className="w-4 h-4"/>}{addLoading?"Adding...":"Add to Knowledge Base"}
          </button>
        </div>
      </div>
    </div>
  )
}
