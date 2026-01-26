"use client"

import { MoreHorizontal, TrendingUp } from "lucide-react"

interface EngagementStatsProps {
  views: number
  data?: number[]
}

export function EngagementStats({ views, data = [20, 35, 25, 45, 30, 55, 40, 60, 45, 70, 55, 80] }: EngagementStatsProps) {
  const maxValue = Math.max(...data)

  return (
    <div className="bg-white rounded-2xl p-6 border border-gray-100">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-gray-900">Your Engagement</h3>
        <button className="p-1 hover:bg-gray-100 rounded">
          <MoreHorizontal className="w-5 h-5 text-gray-400" />
        </button>
      </div>

      <div className="flex items-baseline gap-2 mb-2">
        <span className="text-4xl font-bold text-gray-900">{views}</span>
        <div className="flex items-center gap-1 text-green-500">
          <TrendingUp className="w-4 h-4" />
          <span className="text-sm font-medium">+12%</span>
        </div>
      </div>

      <p className="text-sm text-gray-500 mb-6">Recruiter views on your profile</p>

      {/* Chart */}
      <div className="h-24 flex items-end gap-1">
        {data.map((value, index) => (
          <div
            key={index}
            className="flex-1 bg-gradient-to-t from-[#c5f82a] to-[#a8e000] rounded-t"
            style={{ height: `${(value / maxValue) * 100}%` }}
          />
        ))}
      </div>

      {/* X-axis labels */}
      <div className="flex justify-between mt-2 text-xs text-gray-400">
        <span>Mon</span>
        <span>Tue</span>
        <span>Wed</span>
        <span>Thu</span>
        <span>Fri</span>
        <span>Sat</span>
        <span>Sun</span>
      </div>
    </div>
  )
}
