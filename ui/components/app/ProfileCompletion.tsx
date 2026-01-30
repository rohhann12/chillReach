"use client"

import { MoreHorizontal, Pencil, ChevronLeft, ChevronRight } from "lucide-react"
import Link from "next/link"
import { useState } from "react"

interface ProfileCompletionProps {
  percentage: number
  suggestion?: string
  missingFields?: string[]
}

// Map field names to user-friendly suggestions
const FIELD_SUGGESTIONS: Record<string, string> = {
  "country": "Add your country to find jobs that match your work authorization.",
  "location": "Add your location to discover nearby job opportunities.",
  "phone": "Add your phone number so recruiters can contact you directly.",
  "linkedin": "Add your LinkedIn profile to showcase your professional network.",
  "github": "Add your GitHub profile to highlight your projects and contributions.",
  "portfolio": "Add your portfolio website to showcase your work.",
  "education": "Add your education details to match with relevant positions.",
  "experience": "Add your work experience to stand out to recruiters.",
  "skills": "Add your skills to get matched with the right job opportunities.",
  "certifications": "Add your certifications to demonstrate your expertise.",
  "languages": "Add languages you speak to expand your job opportunities.",
  "salary_expectations": "Add your salary expectations to find matching positions.",
  "job_preferences": "Add your job preferences to get personalized recommendations.",
  "bio": "Add a professional bio to introduce yourself to recruiters.",
  "resume": "Upload your resume for automatic form filling.",
}

export function ProfileCompletion({ percentage, suggestion, missingFields = [] }: ProfileCompletionProps) {
  const [currentIndex, setCurrentIndex] = useState(0)

  // Build suggestions array from missing fields
  const suggestions = missingFields.length > 0
    ? missingFields.map(field => FIELD_SUGGESTIONS[field] || `Complete your ${field.replace(/_/g, ' ')} section.`)
    : suggestion ? [suggestion] : []

  const handlePrev = () => {
    setCurrentIndex(prev => (prev === 0 ? suggestions.length - 1 : prev - 1))
  }

  const handleNext = () => {
    setCurrentIndex(prev => (prev === suggestions.length - 1 ? 0 : prev + 1))
  }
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

      {suggestions.length > 0 && (
        <div className="bg-gray-50 rounded-xl p-4 mb-4">
          <div className="flex items-center justify-between mb-2">
            <h4 className="font-medium text-gray-900">Our Suggestion</h4>
            {suggestions.length > 1 && (
              <div className="flex items-center gap-1">
                <button
                  onClick={handlePrev}
                  className="p-1 hover:bg-gray-200 rounded-full transition-colors"
                >
                  <ChevronLeft className="w-4 h-4 text-gray-600" />
                </button>
                <button
                  onClick={handleNext}
                  className="p-1 hover:bg-gray-200 rounded-full transition-colors"
                >
                  <ChevronRight className="w-4 h-4 text-gray-600" />
                </button>
              </div>
            )}
          </div>
          <p className="text-sm text-gray-600 mb-2">
            {suggestions[currentIndex]}
          </p>
          <Link href="/profile" className="text-sm font-medium text-gray-900 hover:underline">
            Complete Now
          </Link>
          {suggestions.length > 1 && (
            <div className="flex gap-1 mt-3 justify-center">
              {suggestions.map((_, index) => (
                <button
                  key={index}
                  onClick={() => setCurrentIndex(index)}
                  className={`w-2 h-2 rounded-full transition-colors ${
                    index === currentIndex ? "bg-[#c5f82a]" : "bg-gray-200"
                  }`}
                />
              ))}
            </div>
          )}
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
