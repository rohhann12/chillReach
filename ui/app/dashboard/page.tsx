"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { StatsCard } from "@/components/app/StatsCard"
import { ApplicationCard } from "@/components/app/ApplicationCard"
import { JobRecommendationCard } from "@/components/app/JobRecommendationCard"
import { ProfileCompletion } from "@/components/app/ProfileCompletion"
import { EngagementStats } from "@/components/app/EngagementStats"
import { GoogleOAuthConnect } from "@/components/app/GoogleOAuthConnect"
import { FileText, Clock, Mail } from "lucide-react"
import { useState, useEffect } from "react"
import { getDashboardData, DashboardStats, ProfileCompletionResponse, RecentApplication } from "@/lib/api"

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    forms_filled: 0,
    in_progress: 0,
    cold_emails_sent: 0,
    offers_received: 0
  })
  const [profileCompletion, setProfileCompletion] = useState<ProfileCompletionResponse>({
    percentage: 0,
    missing_fields: [],
    suggestion: ""
  })
  const [recentApplications, setRecentApplications] = useState<RecentApplication[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    async function fetchDashboardData() {
      try {
        const data = await getDashboardData()
        setStats(data.stats)
        setProfileCompletion(data.profile_completion)
        setRecentApplications(data.recent_applications)
      } catch (error) {
        console.error("Failed to fetch dashboard data:", error)
      } finally {
        setIsLoading(false)
      }
    }
    fetchDashboardData()
  }, [])

  // Helper to format time ago from created_at
  const formatTimeAgo = (dateString: string) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffInMs = now.getTime() - date.getTime()
    const diffInDays = Math.floor(diffInMs / (1000 * 60 * 60 * 24))
    const diffInHours = Math.floor(diffInMs / (1000 * 60 * 60))

    if (diffInDays > 0) return `${diffInDays} day${diffInDays > 1 ? 's' : ''} ago`
    if (diffInHours > 0) return `${diffInHours} hour${diffInHours > 1 ? 's' : ''} ago`
    return "Just now"
  }

  const jobRecommendations = [
    {
      title: "Lead UI/UX Designer",
      company: "Airbnb",
      location: "London",
      type: "Fulltime",
      experience: "4-5 Years",
      salary: "50K - 60K",
      timeAgo: "2 hours ago",
      logoColor: "bg-gradient-to-br from-pink-500 to-red-400",
      logo: "A",
      suitYouBest: true
    },
    {
      title: "UX Designer",
      company: "Google",
      location: "New York",
      type: "Fulltime",
      experience: "4-5 Years",
      salary: "50K - 60K",
      timeAgo: "1 day ago",
      logoColor: "bg-gradient-to-br from-blue-500 to-green-500",
      logo: "G",
      suitYouBest: true
    }
  ]

  const rightSidebar = (
    <div className="space-y-6">
      <GoogleOAuthConnect />
      <ProfileCompletion
        percentage={profileCompletion.percentage}
        suggestion={profileCompletion.suggestion}
        missingFields={profileCompletion.missing_fields}
      />
    </div>
  )

  return (
    <AppLayout rightSidebar={rightSidebar}>
      <div className="max-w-5xl">
        {/* Page Title */}
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Overview</h1>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <StatsCard label="Forms Filled" value={stats.forms_filled} icon={FileText} />
          <StatsCard label="In Progress" value={stats.in_progress} icon={Clock} />
          <StatsCard label="Cold Emails Sent" value={stats.cold_emails_sent} icon={Mail} />
        </div>

        {/* Recent Apply Section */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Recent Applications</h2>
            <button className="text-sm text-gray-500 hover:text-gray-900">See All</button>
          </div>
          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {[1, 2, 3].map((i) => (
                <div key={i} className="bg-white rounded-2xl p-5 border border-gray-100 animate-pulse">
                  <div className="flex items-start gap-4 mb-4">
                    <div className="w-12 h-12 rounded-xl bg-gray-200" />
                    <div className="flex-1">
                      <div className="h-4 bg-gray-200 rounded w-3/4 mb-2" />
                      <div className="h-3 bg-gray-200 rounded w-1/2" />
                    </div>
                  </div>
                  <div className="flex gap-2 mb-4">
                    <div className="h-6 bg-gray-200 rounded-full w-16" />
                    <div className="h-6 bg-gray-200 rounded-full w-16" />
                  </div>
                </div>
              ))}
            </div>
          ) : recentApplications.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {recentApplications.map((app) => (
                <ApplicationCard
                  key={app.id}
                  title={app.title}
                  company={app.company}
                  location={app.location}
                  type={app.type}
                  experience={app.experience}
                  status={app.status === "In Progress" ? "Applied" : app.status}
                  timeAgo={formatTimeAgo(app.created_at)}
                  logo={app.logo}
                  logoColor={app.logoColor}
                />
              ))}
            </div>
          ) : (
            <div className="bg-white rounded-2xl p-8 border border-gray-100 text-center">
              <p className="text-gray-500">No recent applications yet. Start applying to jobs!</p>
            </div>
          )}
        </div>

        {/* Job Recommendations Section */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Job Recommendation</h2>
            <button className="text-sm text-gray-500 hover:text-gray-900">See All</button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {jobRecommendations.map((job, index) => (
              <JobRecommendationCard key={index} {...job} />
            ))}
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
