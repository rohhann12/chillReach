"use client"

import { useState, useEffect } from "react"
import { AppLayout } from "@/components/app/AppLayout"
import { BarChart3, TrendingUp, Users, CheckCircle2, XCircle, Clock, Calendar, Loader2 } from "lucide-react"
import { getAnalytics, AnalyticsResponse } from "@/lib/api"

export default function AnalyticsPage() {
  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function fetchAnalytics() {
      try {
        const data = await getAnalytics()
        setAnalytics(data)
      } catch (err) {
        console.error("Failed to fetch analytics:", err)
        setError(err instanceof Error ? err.message : "Failed to load analytics")
      } finally {
        setIsLoading(false)
      }
    }
    fetchAnalytics()
  }, [])

  // Build stats array from API data
  const stats = analytics ? [
    { label: "Total Applied", value: String(analytics.stats.total_applied), trend: analytics.stats.total_applied_trend, icon: <BarChart3 className="w-5 h-5 text-blue-600" />, color: "bg-blue-50" },
    { label: "Interviews", value: String(analytics.stats.interviews), trend: analytics.stats.interviews_trend, icon: <Users className="w-5 h-5 text-purple-600" />, color: "bg-purple-50" },
    { label: "Offers", value: String(analytics.stats.offers), trend: analytics.stats.offers_trend, icon: <CheckCircle2 className="w-5 h-5 text-green-600" />, color: "bg-green-50" },
    { label: "Rejections", value: String(analytics.stats.rejections), trend: analytics.stats.rejections_trend, icon: <XCircle className="w-5 h-5 text-red-600" />, color: "bg-red-50" },
  ] : []

  // Map funnel stages to colors
  const funnelColors: Record<string, string> = {
    "Applied": "bg-blue-500",
    "Screening": "bg-indigo-500",
    "Interview": "bg-purple-500",
    "Offer": "bg-green-500",
  }

  const funnelData = analytics?.funnel.map(stage => ({
    ...stage,
    color: funnelColors[stage.stage] || "bg-gray-500"
  })) || []

  // Map weekly activity
  const dailyActivity = analytics?.weekly_activity || []

  // Map status to color for recent activity
  const statusColors: Record<string, string> = {
    "Applied": "text-blue-600 bg-blue-50",
    "Screening": "text-indigo-600 bg-indigo-50",
    "Interview": "text-purple-600 bg-purple-50",
    "Offer": "text-green-600 bg-green-50",
    "Rejected": "text-red-600 bg-red-50",
  }

  if (isLoading) {
    return (
      <AppLayout>
        <div className="flex items-center justify-center py-12">
          <div className="flex flex-col items-center gap-4">
            <Loader2 className="w-8 h-8 animate-spin text-gray-500" />
            <p className="text-gray-500">Loading analytics...</p>
          </div>
        </div>
      </AppLayout>
    )
  }

  if (error) {
    return (
      <AppLayout>
        <div className="bg-red-50 border border-red-200 rounded-2xl p-6 text-center">
          <p className="text-red-700">{error}</p>
        </div>
      </AppLayout>
    )
  }

  return (
    <AppLayout>
      <div className="max-w-6xl">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
          <p className="text-gray-500 mt-1">Track your job search progress and insights</p>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {stats.map((stat, index) => (
            <div key={index} className="bg-white p-5 rounded-2xl border border-gray-100 hover:shadow-md transition-shadow">
              <div className="flex items-center justify-between mb-4">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${stat.color}`}>
                  {stat.icon}
                </div>
                <span className={`text-xs font-medium px-2 py-1 rounded-full ${
                  stat.trend.startsWith('+') ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                }`}>
                  {stat.trend}
                </span>
              </div>
              <div className="text-3xl font-bold text-gray-900 mb-1">{stat.value}</div>
              <div className="text-sm text-gray-500">{stat.label}</div>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Funnel Chart */}
          <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-gray-100">
            <div className="flex items-center justify-between mb-6">
              <h3 className="font-semibold text-gray-900 flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-gray-400" />
                Application Funnel
              </h3>
              <select className="bg-gray-50 border border-gray-200 rounded-xl text-sm px-3 py-1.5 outline-none">
                <option>Last 30 Days</option>
                <option>Last 3 Months</option>
                <option>All Time</option>
              </select>
            </div>
            <div className="space-y-5">
              {funnelData.map((stage, index) => (
                <div key={index} className="relative">
                  <div className="flex items-center justify-between mb-2 text-sm">
                    <span className="font-medium text-gray-700">{stage.stage}</span>
                    <span className="text-gray-500">{stage.count} applications ({stage.percentage}%)</span>
                  </div>
                  <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${stage.color} transition-all duration-1000 ease-out`}
                      style={{ width: `${stage.percentage}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Daily Activity */}
          <div className="bg-white p-6 rounded-2xl border border-gray-100 flex flex-col">
            <h3 className="font-semibold text-gray-900 flex items-center gap-2 mb-6">
              <Calendar className="w-5 h-5 text-gray-400" />
              Weekly Activity
            </h3>
            <div className="flex-1 flex items-end justify-between gap-2 min-h-[180px]">
              {dailyActivity.map((day, index) => (
                <div key={index} className="flex flex-col items-center gap-2 w-full group">
                  <div className="relative w-full flex justify-center">
                    <div
                      className="w-full max-w-[32px] bg-[#c5f82a]/30 rounded-t-lg group-hover:bg-[#c5f82a] transition-colors relative"
                      style={{ height: `${parseInt(day.height) * 2}px` }}
                    >
                      <div className="absolute -top-8 left-1/2 -translate-x-1/2 bg-gray-900 text-white text-xs py-1 px-2 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-10">
                        {day.count} apps
                      </div>
                    </div>
                  </div>
                  <span className="text-xs text-gray-500 font-medium">{day.day}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Recent Activity Table */}
        <div className="mt-6 bg-white rounded-2xl border border-gray-100 overflow-hidden">
          <div className="p-5 border-b border-gray-100">
            <h3 className="font-semibold text-gray-900 flex items-center gap-2">
              <Clock className="w-5 h-5 text-gray-400" />
              Recent Activity
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Company</th>
                  <th className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Role</th>
                  <th className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Status</th>
                  <th className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {analytics?.recent_activity && analytics.recent_activity.length > 0 ? (
                  analytics.recent_activity.map((row, i) => (
                    <tr key={i} className="hover:bg-gray-50 transition-colors">
                      <td className="px-6 py-4 whitespace-nowrap font-medium text-gray-900">{row.company}</td>
                      <td className="px-6 py-4 whitespace-nowrap text-gray-600">{row.role}</td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${statusColors[row.status] || "text-gray-600 bg-gray-50"}`}>
                          {row.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{row.date}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={4} className="px-6 py-8 text-center text-gray-500">
                      No applications yet. Start applying to jobs to see your activity here!
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
