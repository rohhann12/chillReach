"use client"

import { MoreHorizontal, Pencil } from "lucide-react"
import Link from "next/link"

interface ProfileCompletionProps {
  percentage: number
  suggestion?: string
}

export function ProfileCompletion({ percentage, suggestion }: ProfileCompletionProps) {
  const getStatusLabel = (pct: number) => {
    if (pct < 50) return "Incomplete"
    if (pct < 75) return "Standard"
    if (pct < 90) return "Good"
    return "Excellent"
  }

  const getStatusColor = (pct: number) => {
    if (pct < 50) return "text-red-500"
    if (pct < 75) return "text-yellow-500"
    if (pct < 90) return "text-[#c5f82a]"
    return "text-green-500"
  }

  return (
    <div className="bg-white rounded-2xl p-6 border border-gray-100">
      <div className="flex items-center justify-between mb-6">
        <h3 className="font-semibold text-gray-900">Profile Completion</h3>
        <button className="p-1 hover:bg-gray-100 rounded">
          <MoreHorizontal className="w-5 h-5 text-gray-400" />
        </button>
      </div>

      <div className="text-center mb-6">
        <div className="relative inline-flex items-center justify-center">
          <svg className="w-32 h-32 transform -rotate-90">
            <circle
              cx="64"
              cy="64"
              r="56"
              stroke="#e5e7eb"
              strokeWidth="8"
              fill="none"
            />
            <circle
              cx="64"
              cy="64"
              r="56"
              stroke="#c5f82a"
              strokeWidth="8"
              fill="none"
              strokeLinecap="round"
              strokeDasharray={`${(percentage / 100) * 352} 352`}
            />
          </svg>
          <div className="absolute flex flex-col items-center">
            <span className="text-4xl font-bold text-gray-900">{percentage}%</span>
            <span className={`text-sm font-medium ${getStatusColor(percentage)}`}>
              {getStatusLabel(percentage)}
            </span>
          </div>
        </div>
      </div>

      <p className="text-sm text-gray-600 text-center mb-4">
        It&apos;s already great, but it still needs to be even better to impress the recruiter
      </p>

      {suggestion && (
        <div className="bg-gray-50 rounded-xl p-4 mb-4">
          <h4 className="font-medium text-gray-900 mb-2">Our Suggestion</h4>
          <p className="text-sm text-gray-600 mb-2">
            {suggestion}
          </p>
          <button className="text-sm font-medium text-gray-900 hover:underline">
            Read More
          </button>
          <div className="flex gap-1 mt-3">
            <div className="w-2 h-2 rounded-full bg-[#c5f82a]" />
            <div className="w-2 h-2 rounded-full bg-gray-200" />
            <div className="w-2 h-2 rounded-full bg-gray-200" />
          </div>
        </div>
      )}

      <Link
        href="/profile"
        className="flex items-center justify-center gap-2 w-full py-3 bg-[#c5f82a] text-black rounded-xl font-medium hover:bg-[#b5e825] transition-colors"
      >
        <Pencil className="w-4 h-4" />
        Edit Profile
      </Link>
    </div>
  )
}
