"use client"
import { useEffect } from "react"
import { useRouter } from "next/navigation"

export default function Root() {
  const router = useRouter()
  useEffect(() => {
    const token = typeof window !== "undefined" ? localStorage.getItem("sentinel_token") : null
    router.replace(token ? "/dashboard" : "/login")
  }, [router])
  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="flex items-center gap-3 text-muted-foreground text-sm">
        <div className="w-2 h-2 rounded-full bg-blue-500 live-dot" />
        Loading SENTINEL...
      </div>
    </div>
  )
}
