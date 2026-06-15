"use client"
import { useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"
import Link from "next/link"
import { Shield, LayoutDashboard, AlertTriangle, Activity, Database, FileText, Eye, Server, Cpu, LogOut, Menu, X, ChevronRight } from "lucide-react"
import { clearToken } from "@/lib/api"
import { cn } from "@/lib/utils"

const NAV = [
  { href:"/dashboard", label:"Overview", icon:LayoutDashboard },
  { href:"/dashboard/query", label:"AI Query", icon:Cpu },
  { href:"/dashboard/violations", label:"Violations", icon:AlertTriangle },
  { href:"/dashboard/traces", label:"Traces", icon:Activity },
  { href:"/dashboard/compliance", label:"Compliance", icon:FileText },
  { href:"/dashboard/rag", label:"Knowledge Base", icon:Database },
  { href:"/dashboard/observability", label:"Observability", icon:Eye },
  { href:"/dashboard/system", label:"System Health", icon:Server },
]

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const [user, setUser] = useState<{email:string; role:string; full_name?:string}|null>(null)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const token = localStorage.getItem("sentinel_token")
    if (!token) { router.replace("/login"); return }
    const u = localStorage.getItem("sentinel_user")
    if (u) setUser(JSON.parse(u))
  }, [router])

  const logout = () => { clearToken(); router.push("/login") }

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      {open && <div className="fixed inset-0 bg-black/50 z-20 md:hidden" onClick={()=>setOpen(false)} />}
      <aside className={cn("fixed md:static inset-y-0 left-0 z-30 w-64 bg-card border-r border-border flex flex-col transition-transform duration-200", open?"translate-x-0":"-translate-x-full md:translate-x-0")}>
        <div className="p-5 border-b border-border flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center">
              <Shield className="w-4 h-4 text-blue-400" />
            </div>
            <div>
              <div className="font-bold text-white text-sm">SENTINEL</div>
              <div className="text-[10px] text-muted-foreground uppercase tracking-widest">AI Governance</div>
            </div>
          </div>
          <button onClick={()=>setOpen(false)} className="md:hidden text-muted-foreground"><X className="w-4 h-4" /></button>
        </div>
        <div className="px-4 py-2 border-b border-border">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <div className="w-1.5 h-1.5 rounded-full bg-green-400 live-dot" />System Active
          </div>
        </div>
        <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto">
          {NAV.map(item => {
            const active = pathname===item.href || (item.href!=="/dashboard" && pathname.startsWith(item.href))
            return (
              <Link key={item.href} href={item.href} onClick={()=>setOpen(false)}
                className={cn("flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all", active?"bg-blue-500/10 text-blue-400 border border-blue-500/20":"text-muted-foreground hover:text-white hover:bg-secondary")}>
                <item.icon className="w-4 h-4 flex-shrink-0" />
                {item.label}
                {active && <ChevronRight className="w-3 h-3 ml-auto text-blue-400" />}
              </Link>
            )
          })}
        </nav>
        <div className="p-4 border-t border-border">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-8 h-8 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 text-xs font-bold uppercase">
              {user?.email?.charAt(0)||"U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-white truncate">{user?.full_name||user?.email}</p>
              <p className="text-[10px] text-muted-foreground capitalize">{user?.role||"analyst"}</p>
            </div>
          </div>
          <button onClick={logout} className="w-full flex items-center gap-2 px-3 py-2 text-xs text-muted-foreground hover:text-red-400 hover:bg-red-500/5 rounded-lg transition-colors">
            <LogOut className="w-3 h-3" />Sign Out
          </button>
        </div>
      </aside>
      <div className="flex-1 flex flex-col overflow-hidden min-w-0">
        <header className="h-14 border-b border-border flex items-center px-4 gap-3 flex-shrink-0">
          <button onClick={()=>setOpen(true)} className="md:hidden text-muted-foreground hover:text-white"><Menu className="w-5 h-5" /></button>
          <div className="flex-1" />
          <span className="text-xs text-muted-foreground">{new Date().toLocaleDateString("en-US",{weekday:"short",month:"short",day:"numeric"})}</span>
          <div className="w-px h-4 bg-border" />
          <div className="flex items-center gap-1.5 text-xs text-green-400"><div className="w-1.5 h-1.5 rounded-full bg-green-400 live-dot" />Live</div>
        </header>
        <main className="flex-1 overflow-y-auto p-6">{children}</main>
      </div>
    </div>
  )
}
