"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { StatsCard } from "@/components/app/StatsCard"
import { ApplicationCard } from "@/components/app/ApplicationCard"
import { JobRecommendationCard } from "@/components/app/JobRecommendationCard"
import { ProfileCompletion } from "@/components/app/ProfileCompletion"
import { EngagementStats } from "@/components/app/EngagementStats"
import { FileText, Users, Monitor, Gift } from "lucide-react"
import { useState } from "react"

const APPLICATION_TABS = [
  "All Applications",
  "Interview",
  "Screening",
  "Assessment",
  "Offering",
  "Acceptance",
  "Reject"
]

const JOB_TABS = [
  "For You",
  "Trending Jobs",
  "New This Week",
  "Nearby Opportunities",
  "Urgently Hiring"
]

export default function Dashboard() {
  const [activeAppTab, setActiveAppTab] = useState("All Applications")
  const [activeJobTab, setActiveJobTab] = useState("For You")

  const recentApplications = [
    {
      title: "Sales & Marketing",
      company: "Slack",
      location: "California",
      type: "Fulltime",
      experience: "4-5 Years",
      status: "Applied" as const,
      timeAgo: "2 days ago",
      logoColor: "bg-gradient-to-br from-purple-500 to-pink-500",
      logo: "S"
    },
    {
      title: "Project Manager",
      company: "Tesla",
      location: "New York",
      type: "Fulltime",
      experience: "4-5 Years",
      status: "Interview" as const,
      timeAgo: "2 days ago",
      logoColor: "bg-gradient-to-br from-red-500 to-red-600",
      logo: "T"
    },
    {
      title: "Lead UI/UX Designer",
      company: "Airbnb",
      location: "London",
      type: "Fulltime",
      experience: "4-5 Years",
      status: "Screening" as const,
      timeAgo: "2 days ago",
      logoColor: "bg-gradient-to-br from-pink-500 to-red-400",
      logo: "A"
    }
  ]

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
      <ProfileCompletion
        percentage={78}
        suggestion="Add your contact details so recruiters can reach out with the roles you've been waiting for..."
      />
      <EngagementStats views={29} />
    </div>
  )

  return (
    <AppLayout rightSidebar={rightSidebar}>
      <div className="max-w-5xl">
        {/* Page Title */}
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Overview</h1>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatsCard label="Top Applications" value={124} icon={FileText} />
          <StatsCard label="Interviews" value="08" icon={Users} />
          <StatsCard label="In Screening" value={15} icon={Monitor} />
          <StatsCard label="Offers Received" value="03" icon={Gift} />
        </div>

        {/* Application Status Tabs */}
        <div className="flex items-center gap-2 mb-6 overflow-x-auto pb-2">
          {APPLICATION_TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveAppTab(tab)}
              className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors ${
                activeAppTab === tab
                  ? "bg-gray-900 text-white"
                  : "bg-white border border-gray-200 text-gray-600 hover:bg-gray-50"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Recent Apply Section */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Recent Apply</h2>
            <button className="text-sm text-gray-500 hover:text-gray-900">See All</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {recentApplications.map((app, index) => (
              <ApplicationCard key={index} {...app} />
            ))}
          </div>
        </div>

        {/* Job Recommendations Section */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Job Recommendation</h2>
            <button className="text-sm text-gray-500 hover:text-gray-900">See All</button>
          </div>

          {/* Job Tabs */}
          <div className="flex items-center gap-2 mb-6 overflow-x-auto pb-2">
            {JOB_TABS.map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveJobTab(tab)}
                className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors ${
                  activeJobTab === tab
                    ? "bg-gray-900 text-white"
                    : "bg-white border border-gray-200 text-gray-600 hover:bg-gray-50"
                }`}
              >
                {tab}
              </button>
            ))}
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
