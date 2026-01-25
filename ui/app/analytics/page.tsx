"use client"

import { Navigation } from "@/components/Navigation"
import { BarChart3, TrendingUp, Users, CheckCircle2, XCircle, Clock, Calendar } from "lucide-react"

export default function AnalyticsPage() {
    // Mock Data
    const stats = [
        { label: "Total Applied", value: "142", trend: "+12%", icon: <BarChart3 className="w-5 h-5 text-blue-600" />, color: "bg-blue-50" },
        { label: "Interviews", value: "18", trend: "+5%", icon: <Users className="w-5 h-5 text-purple-600" />, color: "bg-purple-50" },
        { label: "Offers", value: "3", trend: "+1", icon: <CheckCircle2 className="w-5 h-5 text-green-600" />, color: "bg-green-50" },
        { label: "Rejections", value: "45", trend: "-2%", icon: <XCircle className="w-5 h-5 text-red-600" />, color: "bg-red-50" },
    ]

    const funnelData = [
        { stage: "Applied", count: 142, percentage: 100, color: "bg-blue-500" },
        { stage: "Screening", count: 86, percentage: 60, color: "bg-indigo-500" },
        { stage: "Interview", count: 18, percentage: 12, color: "bg-purple-500" },
        { stage: "Offer", count: 3, percentage: 2, color: "bg-green-500" },
    ]

    const dailyActivity = [
        { day: "Mon", count: 12, height: "60%" },
        { day: "Tue", count: 18, height: "90%" },
        { day: "Wed", count: 8, height: "40%" },
        { day: "Thu", count: 15, height: "75%" },
        { day: "Fri", count: 10, height: "50%" },
        { day: "Sat", count: 5, height: "25%" },
        { day: "Sun", count: 3, height: "15%" },
    ]

    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-7xl mx-auto px-4">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-[#0f172a]">Analytics</h1>
                    <p className="text-gray-500 mt-1">Track your job search progress and insights</p>
                </div>

                {/* Stats Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    {stats.map((stat, index) => (
                        <div key={index} className="bg-white p-6 rounded-2xl border border-gray-100 shadow-sm hover:shadow-md transition-shadow">
                            <div className="flex items-center justify-between mb-4">
                                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${stat.color}`}>
                                    {stat.icon}
                                </div>
                                <span className={`text-xs font-medium px-2 py-1 rounded-full ${stat.trend.startsWith('+') ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                                    }`}>
                                    {stat.trend}
                                </span>
                            </div>
                            <div className="text-3xl font-bold text-gray-900 mb-1">{stat.value}</div>
                            <div className="text-sm text-gray-500">{stat.label}</div>
                        </div>
                    ))}
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    {/* Funnel Chart */}
                    <div className="lg:col-span-2 bg-white p-8 rounded-2xl border border-gray-100 shadow-sm">
                        <div className="flex items-center justify-between mb-8">
                            <h3 className="font-bold text-gray-900 flex items-center gap-2">
                                <TrendingUp className="w-5 h-5 text-gray-400" />
                                Application Funnel
                            </h3>
                            <select className="bg-gray-50 border border-gray-200 rounded-lg text-sm px-3 py-1.5 outline-none">
                                <option>Last 30 Days</option>
                                <option>Last 3 Months</option>
                                <option>All Time</option>
                            </select>
                        </div>
                        <div className="space-y-6">
                            {funnelData.map((stage, index) => (
                                <div key={index} className="relative">
                                    <div className="flex items-center justify-between mb-2 text-sm">
                                        <span className="font-medium text-gray-700">{stage.stage}</span>
                                        <span className="text-gray-500">{stage.count} applications ({stage.percentage}%)</span>
                                    </div>
                                    <div className="h-4 bg-gray-100 rounded-full overflow-hidden">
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
                    <div className="bg-white p-8 rounded-2xl border border-gray-100 shadow-sm flex flex-col">
                        <h3 className="font-bold text-gray-900 flex items-center gap-2 mb-8">
                            <Calendar className="w-5 h-5 text-gray-400" />
                            Weekly Activity
                        </h3>
                        <div className="flex-1 flex items-end justify-between gap-2 min-h-[200px]">
                            {dailyActivity.map((day, index) => (
                                <div key={index} className="flex flex-col items-center gap-2 w-full group">
                                    <div className="relative w-full flex justify-center">
                                        <div
                                            className="w-full max-w-[40px] bg-blue-100 rounded-t-lg group-hover:bg-blue-600 transition-colors relative"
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
                <div className="mt-8 bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">
                    <div className="p-6 border-b border-gray-100">
                        <h3 className="font-bold text-gray-900 flex items-center gap-2">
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
                                {[
                                    { company: "Vercel", role: "Frontend Engineer", status: "Interview", date: "Today", color: "text-purple-600 bg-purple-50" },
                                    { company: "Linear", role: "Product Designer", status: "Applied", date: "Yesterday", color: "text-blue-600 bg-blue-50" },
                                    { company: "Airbnb", role: "Software Engineer", status: "Rejected", date: "2 days ago", color: "text-red-600 bg-red-50" },
                                    { company: "Notion", role: "Marketing Manager", status: "Screening", date: "3 days ago", color: "text-indigo-600 bg-indigo-50" },
                                ].map((row, i) => (
                                    <tr key={i} className="hover:bg-gray-50 transition-colors">
                                        <td className="px-6 py-4 whitespace-nowrap font-medium text-gray-900">{row.company}</td>
                                        <td className="px-6 py-4 whitespace-nowrap text-gray-600">{row.role}</td>
                                        <td className="px-6 py-4 whitespace-nowrap">
                                            <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${row.color}`}>
                                                {row.status}
                                            </span>
                                        </td>
                                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{row.date}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            </main>
        </div>
    )
}
