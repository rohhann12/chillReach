"use client"

import { Bookmark } from "lucide-react"

interface JobRecommendationCardProps {
  title: string
  company: string
  location: string
  type: string
  experience: string
  salary: string
  timeAgo: string
  logo?: string
  logoColor?: string
  suitYouBest?: boolean
  onApply?: () => void
  onSave?: () => void
}

export function JobRecommendationCard({
  title,
  company,
  location,
  type,
  experience,
  salary,
  timeAgo,
  logo,
  logoColor = "bg-gradient-to-br from-pink-500 to-red-500",
  suitYouBest = false,
  onApply,
  onSave
}: JobRecommendationCardProps) {
  return (
    <div className="bg-white rounded-2xl p-5 border border-gray-100 hover:shadow-md transition-shadow">
      {suitYouBest && (
        <span className="inline-block px-3 py-1 bg-gray-900 text-white rounded-full text-xs font-medium mb-3">
          Suit You Best!
        </span>
      )}

      <div className="flex items-start justify-between mb-4">
        <div className="flex items-start gap-3">
          <div className={`w-10 h-10 rounded-xl ${logoColor} flex items-center justify-center text-white font-bold text-sm`}>
            {logo || company.charAt(0)}
          </div>
          <div>
            <h3 className="font-semibold text-gray-900">{title}</h3>
            <p className="text-sm text-gray-500">{company} • {location}</p>
          </div>
        </div>
        <span className="text-xs text-gray-400">{timeAgo}</span>
      </div>

      <div className="flex flex-wrap gap-2 mb-4">
        <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
          {type}
        </span>
        <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
          Onsite
        </span>
        <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
          {experience}
        </span>
        <span className="ml-auto font-semibold text-gray-900">{salary}</span>
      </div>

      <div className="flex items-center gap-3">
        <button
          onClick={onApply}
          className="flex-1 py-2.5 bg-white border border-gray-200 rounded-xl text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
        >
          Apply Now
        </button>
        <button
          onClick={onSave}
          className="p-2.5 bg-white border border-gray-200 rounded-xl hover:bg-gray-50 transition-colors"
        >
          <Bookmark className="w-5 h-5 text-gray-500" />
        </button>
      </div>
    </div>
  )
}
