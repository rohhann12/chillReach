"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { GamifiedQuestionModal } from "@/components/app/GamifiedQuestionModal"
import { JobDetailModal } from "@/components/JobDetailModal"
import {
  Search,
  Filter,
  MapPin,
  Clock,
  Bookmark,
  ChevronLeft,
  ChevronRight,
  Sparkles,
  X
} from "lucide-react"
import { useState, useEffect, useCallback } from "react"
import { getJobs, saveSelectedJobs, JobData, updateProfile } from "@/lib/api"

const FILTERS = {
  type: ["Full-time", "Part-time", "Contract", "Internship", "Remote"],
  experience: ["Entry Level", "Mid Level", "Senior", "Lead", "Executive"],
  salary: ["$0-50K", "$50K-100K", "$100K-150K", "$150K+"]
}

const JOB_TABS = [
  "All Jobs",
  "For You",
  "Remote",
  "New This Week",
  "Urgently Hiring"
]

// Questions to ask for missing profile info
const PROFILE_QUESTIONS = [
  {
    key: "location",
    question: "Where are you located?",
    benefit: "This helps us find 20+ more jobs near you!",
    placeholder: "e.g., San Francisco, CA"
  },
  {
    key: "experience",
    question: "How many years of experience do you have?",
    benefit: "We can match you with 15+ more relevant roles!",
    placeholder: "e.g., 5 years"
  },
  {
    key: "skills",
    question: "What are your top 3 skills?",
    benefit: "Unlock 30+ jobs matching your expertise!",
    placeholder: "e.g., React, TypeScript, Node.js"
  },
  {
    key: "salary",
    question: "What's your expected salary range?",
    benefit: "Filter jobs that match your expectations!",
    placeholder: "e.g., $100K-150K"
  }
]

interface EnhancedJobCardProps {
  job: JobData
  isSelected: boolean
  onSelect: () => void
  onClick: () => void
  onSave: () => void
}

function EnhancedJobCard({ job, isSelected, onSelect, onClick, onSave }: EnhancedJobCardProps) {
  const getLogoColor = (company: string) => {
    const colors = [
      "bg-gradient-to-br from-blue-500 to-blue-600",
      "bg-gradient-to-br from-purple-500 to-pink-500",
      "bg-gradient-to-br from-green-500 to-teal-500",
      "bg-gradient-to-br from-orange-500 to-red-500",
      "bg-gradient-to-br from-indigo-500 to-purple-500"
    ]
    const index = company.charCodeAt(0) % colors.length
    return colors[index]
  }

  return (
    <div
      className={`bg-white rounded-2xl p-5 border-2 transition-all hover:shadow-lg cursor-pointer ${
        isSelected ? "border-[#c5f82a] shadow-md" : "border-gray-100 hover:border-gray-200"
      }`}
    >
      <div className="flex items-start gap-4">
        <input
          type="checkbox"
          checked={isSelected}
          onChange={onSelect}
          className="mt-1 w-5 h-5 rounded border-gray-300 text-[#c5f82a] focus:ring-[#c5f82a]"
        />

        <div className="flex-1" onClick={onClick}>
          <div className="flex items-start justify-between mb-3">
            <div className="flex items-center gap-3">
              <div className={`w-12 h-12 rounded-xl ${getLogoColor(job.company || "U")} flex items-center justify-center text-white font-bold`}>
                {(job.company || "U").charAt(0)}
              </div>
              <div>
                <h3 className="font-semibold text-gray-900">{job.title}</h3>
                <p className="text-sm text-gray-500">{job.company || job.companyName || "Unknown"} • {job.location || "Remote"}</p>
              </div>
            </div>
            <button
              onClick={(e) => {
                e.stopPropagation()
                onSave()
              }}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <Bookmark className="w-5 h-5 text-gray-400" />
            </button>
          </div>

          <div className="flex flex-wrap gap-2 mb-3">
            <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
              {job.employmentType || "Full-time"}
            </span>
            <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium flex items-center gap-1">
              <MapPin className="w-3 h-3" />
              {job.location?.includes("Remote") ? "Remote" : "On-site"}
            </span>
            <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {job.postedAt || "Recently"}
            </span>
          </div>

          {job.salaryRange && (
            <p className="text-sm font-semibold text-gray-900">{job.salaryRange}</p>
          )}
        </div>
      </div>
    </div>
  )
}

export default function JobsPage() {
  const [jobs, setJobs] = useState<JobData[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [totalJobs, setTotalJobs] = useState(0)
  const [pageSize] = useState(20)
  const [selectedJobIds, setSelectedJobIds] = useState<Set<string>>(new Set())
  const [applyingJobs, setApplyingJobs] = useState(false)
  const [selectedJobForDetail, setSelectedJobForDetail] = useState<JobData | null>(null)
  const [activeTab, setActiveTab] = useState("All Jobs")

  const [selectedFilters, setSelectedFilters] = useState({
    type: [] as string[],
    experience: [] as string[],
    salary: [] as string[]
  })
  const [searchQuery, setSearchQuery] = useState("")
  const [showFilters, setShowFilters] = useState(false)

  // Gamified questions
  const [showQuestion, setShowQuestion] = useState(false)
  const [currentQuestion, setCurrentQuestion] = useState(0)
  const [answeredQuestions, setAnsweredQuestions] = useState<string[]>([])

  // Check for missing profile info and show gamified questions
  useEffect(() => {
    const answered = JSON.parse(localStorage.getItem("answeredProfileQuestions") || "[]")
    setAnsweredQuestions(answered)

    // Show question after a delay if there are unanswered questions
    const unanswered = PROFILE_QUESTIONS.filter(q => !answered.includes(q.key))
    if (unanswered.length > 0 && !loading) {
      const timer = setTimeout(() => {
        const nextIndex = PROFILE_QUESTIONS.findIndex(q => !answered.includes(q.key))
        if (nextIndex !== -1) {
          setCurrentQuestion(nextIndex)
          setShowQuestion(true)
        }
      }, 3000)
      return () => clearTimeout(timer)
    }
  }, [loading])

  const fetchJobs = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await getJobs({
        page,
        page_size: pageSize,
        title: searchQuery || undefined,
        employment_type: selectedFilters.type.length > 0 ? selectedFilters.type[0] : undefined,
      })
      setJobs(response.jobs)
      setTotalJobs(response.total)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch jobs")
    } finally {
      setLoading(false)
    }
  }, [page, pageSize, searchQuery, selectedFilters.type])

  useEffect(() => {
    fetchJobs()
  }, [fetchJobs])

  const toggleJobSelection = (jobId: string) => {
    setSelectedJobIds(prev => {
      const next = new Set(prev)
      if (next.has(jobId)) {
        next.delete(jobId)
      } else {
        next.add(jobId)
      }
      return next
    })
  }

  const handleJobClick = (job: JobData) => {
    setSelectedJobForDetail(job)
  }

  const handleApplySelected = async () => {
    if (selectedJobIds.size === 0) return

    setApplyingJobs(true)
    try {
      await saveSelectedJobs(Array.from(selectedJobIds))
      setSelectedJobIds(new Set())
      alert(`Successfully saved ${selectedJobIds.size} jobs for application!`)
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to save selected jobs")
    } finally {
      setApplyingJobs(false)
    }
  }

  const handleQuestionSubmit = async (value: string) => {
    const question = PROFILE_QUESTIONS[currentQuestion]
    const newAnswered = [...answeredQuestions, question.key]
    setAnsweredQuestions(newAnswered)
    localStorage.setItem("answeredProfileQuestions", JSON.stringify(newAnswered))

    // Try to update profile with the answer
    try {
      await updateProfile({ [question.key]: value })
    } catch {
      // Silently fail - we'll still save locally
      localStorage.setItem(`profile_${question.key}`, value)
    }

    // Show next question after a delay
    const nextIndex = PROFILE_QUESTIONS.findIndex((q, i) => i > currentQuestion && !newAnswered.includes(q.key))
    if (nextIndex !== -1) {
      setTimeout(() => {
        setCurrentQuestion(nextIndex)
        setShowQuestion(true)
      }, 5000)
    }
  }

  const totalPages = Math.ceil(totalJobs / pageSize)

  const toggleFilter = (category: keyof typeof selectedFilters, value: string) => {
    setSelectedFilters(prev => {
      const current = prev[category]
      const updated = current.includes(value)
        ? current.filter(item => item !== value)
        : [...current, value]
      return { ...prev, [category]: updated }
    })
    setPage(1)
  }

  const clearFilters = () => {
    setSelectedFilters({ type: [], experience: [], salary: [] })
    setSearchQuery("")
    setPage(1)
  }

  const activeFiltersCount =
    selectedFilters.type.length +
    selectedFilters.experience.length +
    selectedFilters.salary.length

  return (
    <AppLayout>
      <div className="max-w-6xl">
        {/* Page Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Explore Jobs</h1>
            <p className="text-gray-500 mt-1">{totalJobs.toLocaleString()} jobs available</p>
          </div>

          {selectedJobIds.size > 0 && (
            <button
              onClick={handleApplySelected}
              disabled={applyingJobs}
              className="flex items-center gap-2 px-6 py-3 bg-[#c5f82a] text-black rounded-xl font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50"
            >
              <Sparkles className="w-5 h-5" />
              {applyingJobs ? "Saving..." : `Apply to ${selectedJobIds.size} Jobs`}
            </button>
          )}
        </div>

        {/* Search and Filter Bar */}
        <div className="bg-white rounded-2xl p-4 border border-gray-100 mb-6">
          <div className="flex flex-col md:flex-row gap-4">
            {/* Search Input */}
            <div className="flex-1 flex items-center gap-3 px-4 py-2 bg-gray-50 rounded-xl">
              <Search className="w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder="Search job title, company, or keywords..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && fetchJobs()}
                className="flex-1 bg-transparent outline-none text-gray-700 placeholder-gray-400"
              />
            </div>

            {/* Filter Button */}
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl font-medium transition-colors ${
                showFilters || activeFiltersCount > 0
                  ? "bg-gray-900 text-white"
                  : "bg-gray-100 text-gray-700 hover:bg-gray-200"
              }`}
            >
              <Filter className="w-5 h-5" />
              Filters
              {activeFiltersCount > 0 && (
                <span className="px-2 py-0.5 bg-[#c5f82a] text-black text-xs rounded-full">
                  {activeFiltersCount}
                </span>
              )}
            </button>
          </div>

          {/* Filter Options */}
          {showFilters && (
            <div className="mt-4 pt-4 border-t border-gray-100">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-medium text-gray-900">Filter by</h3>
                {activeFiltersCount > 0 && (
                  <button
                    onClick={clearFilters}
                    className="text-sm text-gray-500 hover:text-gray-900 flex items-center gap-1"
                  >
                    <X className="w-4 h-4" />
                    Clear all
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {/* Job Type */}
                <div>
                  <h4 className="text-sm font-medium text-gray-500 mb-3">Job Type</h4>
                  <div className="flex flex-wrap gap-2">
                    {FILTERS.type.map(type => (
                      <button
                        key={type}
                        onClick={() => toggleFilter("type", type)}
                        className={`px-3 py-1.5 rounded-full text-sm font-medium transition-colors ${
                          selectedFilters.type.includes(type)
                            ? "bg-gray-900 text-white"
                            : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                        }`}
                      >
                        {type}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Experience */}
                <div>
                  <h4 className="text-sm font-medium text-gray-500 mb-3">Experience Level</h4>
                  <div className="flex flex-wrap gap-2">
                    {FILTERS.experience.map(exp => (
                      <button
                        key={exp}
                        onClick={() => toggleFilter("experience", exp)}
                        className={`px-3 py-1.5 rounded-full text-sm font-medium transition-colors ${
                          selectedFilters.experience.includes(exp)
                            ? "bg-gray-900 text-white"
                            : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                        }`}
                      >
                        {exp}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Salary */}
                <div>
                  <h4 className="text-sm font-medium text-gray-500 mb-3">Salary Range</h4>
                  <div className="flex flex-wrap gap-2">
                    {FILTERS.salary.map(sal => (
                      <button
                        key={sal}
                        onClick={() => toggleFilter("salary", sal)}
                        className={`px-3 py-1.5 rounded-full text-sm font-medium transition-colors ${
                          selectedFilters.salary.includes(sal)
                            ? "bg-gray-900 text-white"
                            : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                        }`}
                      >
                        {sal}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Job Tabs */}
        <div className="flex items-center gap-2 mb-6 overflow-x-auto pb-2">
          {JOB_TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors ${
                activeTab === tab
                  ? "bg-gray-900 text-white"
                  : "bg-white border border-gray-200 text-gray-600 hover:bg-gray-50"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Job Listings */}
        {loading ? (
          <div className="text-center py-12 bg-white rounded-2xl border border-gray-100">
            <div className="animate-spin w-8 h-8 border-4 border-[#c5f82a] border-t-transparent rounded-full mx-auto mb-4"></div>
            <p className="text-gray-500">Loading jobs...</p>
          </div>
        ) : error ? (
          <div className="text-center py-12 bg-white rounded-2xl border border-red-100">
            <p className="text-red-600 mb-4">{error}</p>
            <button onClick={fetchJobs} className="text-[#c5f82a] hover:underline font-medium">
              Try again
            </button>
          </div>
        ) : jobs.length > 0 ? (
          <>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {jobs.map((job) => (
                <EnhancedJobCard
                  key={job.id}
                  job={job}
                  isSelected={selectedJobIds.has(job.id)}
                  onSelect={() => toggleJobSelection(job.id)}
                  onClick={() => handleJobClick(job)}
                  onSave={() => {}}
                />
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-center gap-4 mt-8">
                <button
                  onClick={() => setPage(p => Math.max(1, p - 1))}
                  disabled={page === 1}
                  className="flex items-center gap-1 px-4 py-2 rounded-xl bg-white border border-gray-200 text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronLeft className="w-4 h-4" />
                  Previous
                </button>
                <span className="text-gray-600">
                  Page {page} of {totalPages}
                </span>
                <button
                  onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                  disabled={page === totalPages}
                  className="flex items-center gap-1 px-4 py-2 rounded-xl bg-white border border-gray-200 text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Next
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            )}
          </>
        ) : (
          <div className="text-center py-12 bg-white rounded-2xl border border-gray-100">
            <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center mx-auto mb-4">
              <Search className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900">No jobs found</h3>
            <p className="text-gray-500 mt-2">Try adjusting your filters or search query.</p>
            <button
              onClick={clearFilters}
              className="mt-4 text-[#c5f82a] hover:underline font-medium"
            >
              Clear all filters
            </button>
          </div>
        )}
      </div>

      {/* Job Detail Modal */}
      {selectedJobForDetail && (
        <JobDetailModal
          job={selectedJobForDetail}
          onClose={() => setSelectedJobForDetail(null)}
        />
      )}

      {/* Gamified Question Modal */}
      {showQuestion && PROFILE_QUESTIONS[currentQuestion] && (
        <GamifiedQuestionModal
          isOpen={showQuestion}
          onClose={() => setShowQuestion(false)}
          question={PROFILE_QUESTIONS[currentQuestion].question}
          benefit={PROFILE_QUESTIONS[currentQuestion].benefit}
          placeholder={PROFILE_QUESTIONS[currentQuestion].placeholder}
          fieldKey={PROFILE_QUESTIONS[currentQuestion].key}
          onSubmit={handleQuestionSubmit}
        />
      )}
    </AppLayout>
  )
}
