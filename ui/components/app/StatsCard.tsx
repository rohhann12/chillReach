"use client"

import { LucideIcon } from "lucide-react"

interface StatsCardProps {
  label: string
  value: string | number
  icon: LucideIcon
  iconBgColor?: string
}

export function StatsCard({ label, value, icon: Icon, iconBgColor = "bg-gray-100" }: StatsCardProps) {
  return (
    <div className="bg-white rounded-2xl p-6 border border-gray-100 flex items-center gap-4">
      <div className="flex-1">
        <p className="text-sm text-gray-500 mb-1">{label}</p>
        <p className="text-3xl font-bold text-gray-900">{value}</p>
      </div>
      <div className={`w-12 h-12 ${iconBgColor} rounded-xl flex items-center justify-center`}>
        <Icon className="w-6 h-6 text-gray-600" />
      </div>
    </div>
  )
}
