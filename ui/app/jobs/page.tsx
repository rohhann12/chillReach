"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { GamifiedQuestionModal } from "@/components/app/GamifiedQuestionModal"
import { JobDetailModal } from "@/components/JobDetailModal"
import {
  Search,
  MapPin,
  Clock,
  Bookmark,
  ChevronLeft,
  ChevronRight,
  Sparkles
} from "lucide-react"
import { useState, useEffect, useCallback } from "react"
import { getJobs, saveSelectedJobs, JobData, updateProfile, saveJob, unsaveJob, getSavedJobIds, getAppliedJobIds } from "@/lib/api"
import { toast } from "sonner"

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
  isSaved: boolean
  onSelect: () => void
  onClick: () => void
  onSaveToggle: () => void
}

function EnhancedJobCard({ job, isSelected, isSaved, onSelect, onClick, onSaveToggle }: EnhancedJobCardProps) {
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
              <div className="min-w-0 flex-1">
                <h3 className="font-semibold text-gray-900 truncate max-w-[280px]" title={job.title}>{job.title}</h3>
                <p className="text-sm text-gray-500 truncate">{job.company || job.companyName || "Unknown"} • {job.location || "Remote"}</p>
              </div>
            </div>
            <button
              onClick={(e) => {
                e.stopPropagation()
                onSaveToggle()
              }}
              className={`p-2 rounded-lg transition-colors ${
                isSaved ? "bg-[#c5f82a]/20 hover:bg-[#c5f82a]/30" : "hover:bg-gray-100"
              }`}
              title={isSaved ? "Remove from saved" : "Save job"}
            >
              <Bookmark className={`w-5 h-5 ${isSaved ? "text-gray-900 fill-[#c5f82a]" : "text-gray-400"}`} />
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
  const [savedJobIds, setSavedJobIds] = useState<Set<string>>(new Set())
  const [appliedJobIds, setAppliedJobIds] = useState<Set<string>>(new Set())
  const [applyingJobs, setApplyingJobs] = useState(false)
  const [selectedJobForDetail, setSelectedJobForDetail] = useState<JobData | null>(null)
  const [searchQuery, setSearchQuery] = useState("")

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

  // Fetch saved and applied job IDs on mount
  useEffect(() => {
    const fetchSavedIds = async () => {
      try {
        const response = await getSavedJobIds()
        // Ensure all IDs are strings for consistent comparison
        setSavedJobIds(new Set(response.job_ids.map(id => String(id))))
      } catch {
        // User might not be logged in, ignore
      }
    }
    const fetchAppliedIds = async () => {
      try {
        const response = await getAppliedJobIds()
        // Ensure all IDs are strings for consistent comparison
        setAppliedJobIds(new Set(response.job_ids.map(id => String(id))))
      } catch {
        // User might not be logged in, ignore
      }
    }
    fetchSavedIds()
    fetchAppliedIds()
  }, [])

  const fetchJobs = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await getJobs({
        page,
        page_size: pageSize,
        title: searchQuery || undefined,
      })
      setJobs(response.jobs)
      setTotalJobs(response.total)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch jobs")
    } finally {
      setLoading(false)
    }
  }, [page, pageSize, searchQuery])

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

  const handleSaveToggle = async (jobId: string) => {
    const isCurrentlySaved = savedJobIds.has(jobId)

    // Optimistically update UI
    setSavedJobIds(prev => {
      const next = new Set(prev)
      if (isCurrentlySaved) {
        next.delete(jobId)
      } else {
        next.add(jobId)
      }
      return next
    })

    try {
      if (isCurrentlySaved) {
        await unsaveJob(jobId)
        toast.success("Job removed from saved")
      } else {
        await saveJob(jobId)
        toast.success("Job saved!", { description: "View it in your saved jobs" })
      }
    } catch (error) {
      // Revert on error
      setSavedJobIds(prev => {
        const next = new Set(prev)
        if (isCurrentlySaved) {
          next.add(jobId)
        } else {
          next.delete(jobId)
        }
        return next
      })
      toast.error("Failed to save job", { description: "Please try again" })
      console.error("Failed to toggle save:", error)
    }
  }

  const handleApplySelected = async () => {
    if (selectedJobIds.size === 0) return

    setApplyingJobs(true)
    const jobCount = selectedJobIds.size
    toast.loading(`Saving ${jobCount} jobs for application...`)
    try {
      const jobsToApply = Array.from(selectedJobIds)
      await saveSelectedJobs(jobsToApply)
      // Add to applied jobs set to hide them immediately
      setAppliedJobIds(prev => new Set([...prev, ...jobsToApply]))
      setSelectedJobIds(new Set())
      toast.dismiss()
      toast.success(`${jobCount} jobs queued!`, { description: "We'll start applying to them soon" })
    } catch (err) {
      toast.dismiss()
      toast.error("Failed to save jobs", { description: err instanceof Error ? err.message : "Please try again" })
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
      toast.success("Profile updated!", { description: "We'll find better matches for you" })
    } catch {
      // Silently fail - we'll still save locally
      localStorage.setItem(`profile_${question.key}`, value)
      toast.success("Answer saved!")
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

          </div>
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
              {jobs
                .filter(job => !appliedJobIds.has(String(job.id)))
                .map((job) => (
                <EnhancedJobCard
                  key={job.id}
                  job={job}
                  isSelected={selectedJobIds.has(job.id)}
                  isSaved={savedJobIds.has(job.id)}
                  onSelect={() => toggleJobSelection(job.id)}
                  onClick={() => handleJobClick(job)}
                  onSaveToggle={() => handleSaveToggle(job.id)}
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
