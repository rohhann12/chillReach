"use client"

import { MoreHorizontal, TrendingUp } from "lucide-react"

interface EngagementStatsProps {
  views: number
  data?: number[]
}

export function EngagementStats({ views, data = [20, 35, 25, 45, 30, 55, 40, 60, 45, 70, 55, 80] }: EngagementStatsProps) {
  const maxValue = Math.max(...data)

  return (
    <>
    
    </>
  )
}
