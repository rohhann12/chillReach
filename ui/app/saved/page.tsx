"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { Search, Bookmark, BookmarkX, MapPin, Building2, Clock, ExternalLink, MoreHorizontal, Trash2 } from "lucide-react"
import { useState, useEffect, useRef } from "react"
import { getSavedJobs, unsaveJob, SavedJob } from "@/lib/api"
import { toast } from "sonner"

interface SavedJobRowProps {
  job: SavedJob
  onUnsave: (jobId: string) => void
}

function SavedJobRow({ job, onUnsave }: SavedJobRowProps) {
  const [showMenu, setShowMenu] = useState(false)
  const [isRemoving, setIsRemoving] = useState(false)
  const menuRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setShowMenu(false)
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  const getLogoColor = (company: string) => {
    const colors = [
      "bg-gradient-to-br from-blue-500 to-blue-600",
      "bg-gradient-to-br from-purple-500 to-pink-500",
      "bg-gradient-to-br from-green-500 to-teal-500",
      "bg-gradient-to-br from-orange-500 to-red-500",
      "bg-gradient-to-br from-indigo-500 to-purple-500"
    ]
    const index = (company?.charCodeAt(0) || 0) % colors.length
    return colors[index]
  }

  const handleUnsave = async () => {
    setIsRemoving(true)
    try {
      await unsaveJob(job.id)
      onUnsave(job.id)
      toast.success("Job removed", { description: "Job removed from your saved list" })
    } catch (error) {
      console.error("Failed to unsave job:", error)
      toast.error("Failed to remove job", { description: "Please try again" })
      setIsRemoving(false)
    }
  }

  const formatDate = (dateStr?: string) => {
    if (!dateStr) return "Recently"
    try {
      const date = new Date(dateStr)
      const now = new Date()
      const diffMs = now.getTime() - date.getTime()
      const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24))

      if (diffDays === 0) return "Today"
      if (diffDays === 1) return "Yesterday"
      if (diffDays < 7) return `${diffDays} days ago`
      if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`
      return `${Math.floor(diffDays / 30)} months ago`
    } catch {
      return "Recently"
    }
  }

  const companyName = job.companyName || "Unknown Company"
  const jobTitle = job.title || "Unknown Position"

  return (
    <div className={`bg-white border border-gray-100 hover:border-gray-200 rounded-xl px-4 py-3 transition-all hover:shadow-sm ${isRemoving ? "opacity-50" : ""}`}>
      <div className="flex items-center gap-4">
        {/* Company Logo */}
        <div className={`w-10 h-10 rounded-lg ${getLogoColor(companyName)} flex items-center justify-center text-white font-semibold text-sm flex-shrink-0`}>
          {companyName.charAt(0).toUpperCase()}
        </div>

        {/* Job Title & Company */}
        <div className="flex-1 min-w-0 max-w-[220px]">
          <h3 className="font-medium text-gray-900 text-sm truncate" title={jobTitle}>
            {jobTitle}
          </h3>
          <p className="text-xs text-gray-500 truncate" title={companyName}>
            {companyName}
          </p>
        </div>

        {/* Location */}
        <div className="hidden md:flex items-center gap-1.5 w-32 flex-shrink-0 text-gray-500">
          <MapPin className="w-3.5 h-3.5 flex-shrink-0" />
          <span className="text-xs truncate" title={job.location || "Remote"}>
            {job.location || "Remote"}
          </span>
        </div>

        {/* Job Type */}
        <div className="hidden lg:block w-24 flex-shrink-0">
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-gray-50 text-gray-600 border border-gray-100">
            {job.employmentType || "Full-time"}
          </span>
        </div>

        {/* Saved Date */}
        <div className="hidden sm:flex items-center gap-1.5 w-28 flex-shrink-0 text-gray-400">
          <Bookmark className="w-3.5 h-3.5 fill-current" />
          <span className="text-xs truncate">{formatDate(job.saved_at)}</span>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 flex-shrink-0">
          {job.applyUrl && (
            <a
              href={job.applyUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 bg-[#c5f82a] hover:bg-[#b5e825] text-black text-xs font-medium rounded-lg transition-colors"
            >
              Apply
              <ExternalLink className="w-3 h-3" />
            </a>
          )}

          <div className="relative" ref={menuRef}>
            <button
              onClick={() => setShowMenu(!showMenu)}
              className="p-1.5 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <MoreHorizontal className="w-4 h-4 text-gray-400" />
            </button>

            {showMenu && (
              <div className="absolute right-0 top-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg py-1 z-10 min-w-[140px]">
                {job.applyUrl && (
                  <a
                    href={job.applyUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="sm:hidden flex items-center gap-2 w-full px-3 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Apply Now
                  </a>
                )}
                <button
                  onClick={() => {
                    setShowMenu(false)
                    handleUnsave()
                  }}
                  disabled={isRemoving}
                  className="flex items-center gap-2 w-full px-3 py-2 text-sm text-red-600 hover:bg-red-50 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                  Remove
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default function SavedJobsPage() {
  const [savedJobs, setSavedJobs] = useState<SavedJob[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState("")
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const pageSize = 20

  useEffect(() => {
    fetchSavedJobs()
  }, [page])

  const fetchSavedJobs = async () => {
    setLoading(true)
    try {
      const response = await getSavedJobs(page, pageSize)
      setSavedJobs(response.jobs)
      setTotal(response.total)
    } catch (error) {
      console.error("Failed to fetch saved jobs:", error)
      toast.error("Failed to load saved jobs", { description: "Please refresh the page" })
    } finally {
      setLoading(false)
    }
  }

  const handleUnsave = (jobId: string) => {
    setSavedJobs(prev => prev.filter(job => job.id !== jobId))
    setTotal(prev => prev - 1)
  }

  const filteredJobs = savedJobs.filter(job => {
    if (!searchQuery) return true
    const query = searchQuery.toLowerCase()
    return (
      (job.title?.toLowerCase().includes(query)) ||
      (job.companyName?.toLowerCase().includes(query)) ||
      (job.location?.toLowerCase().includes(query))
    )
  })

  const totalPages = Math.ceil(total / pageSize)

  return (
    <AppLayout>
      <div className="max-w-6xl">
        {/* Page Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Saved Jobs</h1>
          <p className="text-gray-500 mt-1">Jobs you've bookmarked for later</p>
        </div>

        {/* Stats Card */}
        <div className="bg-white rounded-2xl p-4 border border-gray-100 mb-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-[#c5f82a]/20 rounded-xl flex items-center justify-center">
              <Bookmark className="w-5 h-5 text-gray-700" />
            </div>
            <div>
              <p className="text-2xl font-bold text-gray-900">{total}</p>
              <p className="text-xs text-gray-500">Saved Jobs</p>
            </div>
          </div>
        </div>

        {/* Search Bar */}
        <div className="bg-white rounded-2xl p-4 border border-gray-100 mb-6">
          <div className="flex items-center gap-3 px-4 py-2 bg-gray-50 rounded-xl">
            <Search className="w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search saved jobs by title, company, or location..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="flex-1 bg-transparent outline-none text-gray-700 placeholder-gray-400"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery("")}
                className="p-1 hover:bg-gray-200 rounded-full"
              >
                <BookmarkX className="w-4 h-4 text-gray-400" />
              </button>
            )}
          </div>
        </div>

        {/* Table Header */}
        <div className="hidden md:flex items-center gap-4 px-4 py-2 text-xs font-medium text-gray-500 uppercase tracking-wider">
          <div className="w-10 flex-shrink-0"></div>
          <div className="flex-1 min-w-0 max-w-[220px]">Job</div>
          <div className="w-32 flex-shrink-0">Location</div>
          <div className="hidden lg:block w-24 flex-shrink-0">Type</div>
          <div className="w-28 flex-shrink-0">Saved</div>
          <div className="w-24 flex-shrink-0"></div>
        </div>

        {/* Saved Jobs List */}
        {loading ? (
          <div className="text-center py-12 bg-white rounded-2xl border border-gray-100">
            <div className="animate-spin w-8 h-8 border-4 border-[#c5f82a] border-t-transparent rounded-full mx-auto mb-4"></div>
            <p className="text-gray-500">Loading saved jobs...</p>
          </div>
        ) : filteredJobs.length > 0 ? (
          <>
            <div className="flex flex-col gap-2">
              {filteredJobs.map((job) => (
                <SavedJobRow
                  key={job.id}
                  job={job}
                  onUnsave={handleUnsave}
                />
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-center gap-2 mt-6">
                <button
                  onClick={() => setPage(p => Math.max(1, p - 1))}
                  disabled={page === 1}
                  className="px-4 py-2 text-sm font-medium text-gray-600 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Previous
                </button>
                <span className="text-sm text-gray-500">
                  Page {page} of {totalPages}
                </span>
                <button
                  onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                  disabled={page === totalPages}
                  className="px-4 py-2 text-sm font-medium text-gray-600 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Next
                </button>
              </div>
            )}
          </>
        ) : (
          <div className="text-center py-12 bg-white rounded-2xl border border-gray-100">
            <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center mx-auto mb-4">
              <Bookmark className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900">No saved jobs</h3>
            <p className="text-gray-500 mt-2">
              {searchQuery
                ? "Try adjusting your search query."
                : "Save jobs you're interested in to view them here."}
            </p>
          </div>
        )}
      </div>
    </AppLayout>
  )
}
