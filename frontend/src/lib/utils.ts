import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) { return twMerge(clsx(inputs)) }

export function formatRelativeTime(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime()
  const min = Math.floor(diff/60000)
  if (min < 1) return "just now"
  if (min < 60) return `${min}m ago`
  const hr = Math.floor(min/60)
  if (hr < 24) return `${hr}h ago`
  return `${Math.floor(hr/24)}d ago`
}

export function severityBg(s: string): string {
  return ({critical:"bg-red-500/10 text-red-400 border-red-500/20", high:"bg-orange-500/10 text-orange-400 border-orange-500/20", medium:"bg-yellow-500/10 text-yellow-400 border-yellow-500/20", low:"bg-green-500/10 text-green-400 border-green-500/20"}[s] || "bg-gray-500/10 text-gray-400 border-gray-500/20")
}

export function complianceColor(score: number): string {
  return score >= 85 ? "text-green-400" : score >= 60 ? "text-yellow-400" : "text-red-400"
}

export function truncate(str: string, len = 80): string {
  return str.length > len ? str.slice(0, len) + "…" : str
}
