"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { JobDetailModal } from "@/components/JobDetailModal"
import { Search, MapPin, Clock, Bookmark, ChevronLeft, ChevronRight, Sparkles } from "lucide-react"
import { useState, useEffect, useCallback } from "react"
import { getJobs, saveSelectedJobs, JobData, saveJob, unsaveJob, getSavedJobIds, getAppliedJobIds } from "@/lib/api"
import { toast } from "sonner"

export default function RecommendedJobsPage() {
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

  // Fetch saved and applied job IDs on mount
  useEffect(() => {
    const fetchSavedIds = async () => {
      try {
        const response = await getSavedJobIds()
        setSavedJobIds(new Set(response.job_ids.map(id => String(id))))
      } catch {
        // User might not be logged in, ignore
      }
    }
    const fetchAppliedIds = async () => {
      try {
        const response = await getAppliedJobIds()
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

  const totalPages = Math.ceil(totalJobs / pageSize)

  return (
    <AppLayout>
      <div className="w-full h-screen flex flex-col">
        {/* Page Header */}
        <div className="flex items-center justify-between px-6 py-4 flex-shrink-0">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Recommended Jobs</h1>
            <p className="text-gray-500 mt-1">{totalJobs.toLocaleString()} jobs recommended for you</p>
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

        {/* Search Bar */}
        <div className="bg-white p-3 border-b border-gray-100 px-6 flex-shrink-0">
          <div className="flex items-center gap-3 px-4 py-2 bg-gray-50 rounded-lg">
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

        {/* Jobs Table */}
        {loading ? (
          <div className="text-center py-12 bg-white flex-1">
            <div className="animate-spin w-8 h-8 border-4 border-[#c5f82a] border-t-transparent rounded-full mx-auto mb-4"></div>
            <p className="text-gray-500">Loading jobs...</p>
          </div>
        ) : error ? (
          <div className="text-center py-12 bg-white flex-1">
            <p className="text-red-600 mb-4">{error}</p>
            <button onClick={fetchJobs} className="text-[#c5f82a] hover:underline font-medium">
              Try again
            </button>
          </div>
        ) : jobs.length > 0 ? (
          <>
            <div className="bg-white flex-1 overflow-hidden flex flex-col">
              {/* Column Headers */}
              <div className="px-6 py-3 bg-gray-50 border-b border-gray-100 flex items-center gap-4 text-xs font-semibold text-gray-600 uppercase tracking-wider flex-shrink-0 sticky top-0">
                <div className="w-5 flex-shrink-0"></div>
                <div className="w-64 flex-shrink-0">Job Title</div>
                <div className="w-40 flex-shrink-0">Company</div>
                <div className="w-32 flex-shrink-0">Location</div>
                <div className="w-24 flex-shrink-0">Type</div>
                <div className="w-24 flex-shrink-0">Salary</div>
                <div className="w-16 flex-shrink-0">Posted</div>
                <div className="w-12 flex-shrink-0"></div>
              </div>

              {/* Job Rows */}
              <div className="overflow-x-auto flex-1">
                <div className="divide-y divide-gray-100 min-w-max">
                  {jobs
                    .filter(job => !appliedJobIds.has(String(job.id)))
                    .map((job) => (
                      <div
                        key={job.id}
                        className={`px-6 py-3 flex items-center gap-4 hover:bg-gray-50 transition-colors ${
                          selectedJobIds.has(job.id) ? "bg-[#c5f82a]/5" : ""
                        }`}
                      >
                        <div className="w-5 flex-shrink-0">
                          <input
                            type="checkbox"
                            checked={selectedJobIds.has(job.id)}
                            onChange={() => toggleJobSelection(job.id)}
                            className="w-5 h-5 rounded border-gray-300 text-[#c5f82a] focus:ring-[#c5f82a]"
                          />
                        </div>

                        <div className="w-64 flex-shrink-0">
                          <button
                            onClick={() => handleJobClick(job)}
                            className="font-semibold text-gray-900 hover:text-[#c5f82a] transition-colors text-left truncate block text-sm cursor-pointer w-full"
                            title={job.title}
                          >
                            {job.title}
                          </button>
                        </div>

                        <div className="w-40 flex-shrink-0">
                          <div className="flex items-center gap-2">
                            <div className={`w-8 h-8 rounded-lg ${getLogoColor(job.company || "U")} flex items-center justify-center text-white font-bold text-xs flex-shrink-0`}>
                              {(job.company || "U").charAt(0)}
                            </div>
                            <span className="text-gray-900 text-sm truncate">{job.company || job.companyName || "Unknown"}</span>
                          </div>
                        </div>

                        <div className="w-32 flex-shrink-0">
                          <div className="flex items-center gap-1 text-gray-600 text-sm">
                            <MapPin className="w-3 h-3 flex-shrink-0" />
                            <span className="truncate">{job.location || "Remote"}</span>
                          </div>
                        </div>

                        <div className="w-24 flex-shrink-0">
                          <span className="px-2 py-1 bg-gray-100 text-gray-600 rounded text-xs font-medium whitespace-nowrap">
                            {job.employmentType || "Full-time"}
                          </span>
                        </div>

                        <div className="w-24 flex-shrink-0">
                          <span className="text-gray-900 text-sm whitespace-nowrap">
                            {job.salaryRange || "—"}
                          </span>
                        </div>

                        <div className="w-16 flex-shrink-0">
                          <div className="flex items-center gap-1 text-gray-600 text-xs">
                            <Clock className="w-3 h-3 flex-shrink-0" />
                            <span className="truncate">{job.postedAt || "Recently"}</span>
                          </div>
                        </div>

                        <div className="w-12 flex-shrink-0 flex justify-end">
                          <button
                            onClick={() => handleSaveToggle(job.id)}
                            className={`p-2 rounded-lg transition-colors ${
                              savedJobIds.has(job.id) ? "bg-[#c5f82a]/20 hover:bg-[#c5f82a]/30" : "hover:bg-gray-100"
                            }`}
                            title={savedJobIds.has(job.id) ? "Remove from saved" : "Save job"}
                          >
                            <Bookmark className={`w-4 h-4 ${savedJobIds.has(job.id) ? "text-gray-900 fill-[#c5f82a]" : "text-gray-400"}`} />
                          </button>
                        </div>
                      </div>
                    ))}
                </div>
              </div>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-center gap-4 py-4 border-t border-gray-100 flex-shrink-0">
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
          <div className="text-center py-12 bg-white flex-1 flex flex-col items-center justify-center">
            <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center mx-auto mb-4">
              <Search className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900">No jobs found</h3>
            <p className="text-gray-500 mt-2">Try adjusting your search query.</p>
          </div>
        )}
      </div>

      {/* Job Detail Modal */}
      {selectedJobForDetail && (
        <JobDetailModal
          job={selectedJobForDetail}
          onClose={() => setSelectedJobForDetail(null)}
          onSave={() => {
            handleSaveToggle(selectedJobForDetail.id)
          }}
          onSelect={() => {
            toggleJobSelection(selectedJobForDetail.id)
          }}
          isSaved={savedJobIds.has(selectedJobForDetail.id)}
          isSelected={selectedJobIds.has(selectedJobForDetail.id)}
        />
      )}
    </AppLayout>
  )
}
