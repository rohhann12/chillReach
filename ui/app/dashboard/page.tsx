"use client"

import { Navigation } from "@/components/Navigation"
import { JobCard } from "@/components/JobCard"
import { Search, Filter, Sparkles, ChevronLeft, ChevronRight } from "lucide-react"
import { useState, useEffect, useCallback } from "react"
import { getJobs, saveSelectedJobs, JobData } from "@/lib/api"

const FILTERS = {
    type: ["Full-time", "Part-time", "Contract", "Freelance"],
    location: ["Remote", "On-site", "Hybrid"],
    experience: ["Entry", "Mid-Level", "Senior", "Lead"],
    category: ["Engineering", "Design", "Marketing", "Sales", "Product"]
}

export default function Dashboard() {
    const [jobs, setJobs] = useState<JobData[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)
    const [page, setPage] = useState(1)
    const [totalJobs, setTotalJobs] = useState(0)
    const [pageSize] = useState(20)
    const [selectedJobIds, setSelectedJobIds] = useState<Set<string>>(new Set())
    const [applyingJobs, setApplyingJobs] = useState(false)

    const [selectedFilters, setSelectedFilters] = useState({
        type: [] as string[],
        location: [] as string[],
        experience: [] as string[],
        category: [] as string[]
    })
    const [searchQuery, setSearchQuery] = useState("")

    const fetchJobs = useCallback(async () => {
        setLoading(true)
        setError(null)
        try {
            const response = await getJobs({
                page,
                page_size: pageSize,
                title: searchQuery || undefined,
                location: selectedFilters.location.length > 0 ? selectedFilters.location[0] : undefined,
                employment_type: selectedFilters.type.length > 0 ? selectedFilters.type[0] : undefined,
            })
            setJobs(response.jobs)
            setTotalJobs(response.total)
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to fetch jobs")
        } finally {
            setLoading(false)
        }
    }, [page, pageSize, searchQuery, selectedFilters.location, selectedFilters.type])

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

    const totalPages = Math.ceil(totalJobs / pageSize)

    const toggleFilter = (category: keyof typeof selectedFilters, value: string) => {
        setSelectedFilters(prev => {
            const current = prev[category]
            const updated = current.includes(value)
                ? current.filter(item => item !== value)
                : [...current, value]
            return { ...prev, [category]: updated }
        })
        setPage(1) // Reset to first page when filters change
    }

    // Trigger search on Enter key or with debounce
    const handleSearchKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter') {
            setPage(1)
            fetchJobs()
        }
    }

    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-7xl mx-auto px-4">
                <div className="flex items-center justify-between mb-8">
                    <h1 className="text-3xl font-bold text-[#0f172a]">Find Your Next Role</h1>
                    <div className="flex items-center gap-4">
                        {selectedJobIds.size > 0 && (
                            <button
                                onClick={handleApplySelected}
                                disabled={applyingJobs}
                                className="flex items-center gap-2 px-4 py-2 bg-[#0f172a] text-white rounded-lg hover:bg-[#0f172a]/90 transition-colors font-medium disabled:opacity-50"
                            >
                                <Sparkles className="w-4 h-4" />
                                {applyingJobs ? "Saving..." : `Apply to ${selectedJobIds.size} Selected`}
                            </button>
                        )}
                        <div className="text-gray-500">
                            Showing {jobs.length} of {totalJobs} jobs
                        </div>
                    </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
                    {/* Filters Sidebar */}
                    <div className="lg:col-span-1 space-y-8">
                        {/* Search */}
                        <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-sm">
                            <h3 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
                                <Search className="w-4 h-4" />
                                Search
                            </h3>
                            <input
                                type="text"
                                placeholder="Job title (press Enter to search)..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                onKeyDown={handleSearchKeyDown}
                                className="w-full px-4 py-2 bg-gray-50 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all text-sm"
                            />
                        </div>

                        {/* Filter Groups */}
                        <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-sm space-y-6">
                            <div className="flex items-center justify-between">
                                <h3 className="font-semibold text-gray-900 flex items-center gap-2">
                                    <Filter className="w-4 h-4" />
                                    Filters
                                </h3>
                                {(selectedFilters.type.length > 0 || selectedFilters.location.length > 0 || selectedFilters.experience.length > 0 || selectedFilters.category.length > 0) && (
                                    <button
                                        onClick={() => setSelectedFilters({ type: [], location: [], experience: [], category: [] })}
                                        className="text-xs text-blue-600 hover:text-blue-700 font-medium"
                                    >
                                        Clear all
                                    </button>
                                )}
                            </div>

                            {/* Job Type */}
                            <div>
                                <h4 className="text-sm font-medium text-gray-900 mb-3 block">Job Type</h4>
                                <div className="space-y-2">
                                    {FILTERS.type.map(type => (
                                        <label key={type} className="flex items-center gap-2 cursor-pointer group">
                                            <div className={`w-4 h-4 rounded border flex items-center justify-center transition-colors ${selectedFilters.type.includes(type) ? "bg-blue-600 border-blue-600" : "border-gray-300 group-hover:border-blue-400"}`}>
                                                {selectedFilters.type.includes(type) && <CheckIcon />}
                                            </div>
                                            <input
                                                type="checkbox"
                                                className="hidden"
                                                checked={selectedFilters.type.includes(type)}
                                                onChange={() => toggleFilter('type', type)}
                                            />
                                            <span className="text-sm text-gray-600 group-hover:text-gray-900 transition-colors">{type}</span>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            <div className="h-px bg-gray-100" />

                            {/* Location */}
                            <div>
                                <h4 className="text-sm font-medium text-gray-900 mb-3 block">Location</h4>
                                <div className="space-y-2">
                                    {FILTERS.location.map(loc => (
                                        <label key={loc} className="flex items-center gap-2 cursor-pointer group">
                                            <div className={`w-4 h-4 rounded border flex items-center justify-center transition-colors ${selectedFilters.location.includes(loc) ? "bg-blue-600 border-blue-600" : "border-gray-300 group-hover:border-blue-400"}`}>
                                                {selectedFilters.location.includes(loc) && <CheckIcon />}
                                            </div>
                                            <input
                                                type="checkbox"
                                                className="hidden"
                                                checked={selectedFilters.location.includes(loc)}
                                                onChange={() => toggleFilter('location', loc)}
                                            />
                                            <span className="text-sm text-gray-600 group-hover:text-gray-900 transition-colors">{loc}</span>
                                        </label>
                                    ))}
                                </div>
                            </div>

                            <div className="h-px bg-gray-100" />

                            {/* Experience */}
                            <div>
                                <h4 className="text-sm font-medium text-gray-900 mb-3 block">Experience</h4>
                                <div className="space-y-2">
                                    {FILTERS.experience.map(exp => (
                                        <label key={exp} className="flex items-center gap-2 cursor-pointer group">
                                            <div className={`w-4 h-4 rounded border flex items-center justify-center transition-colors ${selectedFilters.experience.includes(exp) ? "bg-blue-600 border-blue-600" : "border-gray-300 group-hover:border-blue-400"}`}>
                                                {selectedFilters.experience.includes(exp) && <CheckIcon />}
                                            </div>
                                            <input
                                                type="checkbox"
                                                className="hidden"
                                                checked={selectedFilters.experience.includes(exp)}
                                                onChange={() => toggleFilter('experience', exp)}
                                            />
                                            <span className="text-sm text-gray-600 group-hover:text-gray-900 transition-colors">{exp}</span>
                                        </label>
                                    ))}
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Job Listings */}
                    <div className="lg:col-span-3">
                        {loading ? (
                            <div className="text-center py-12 bg-white rounded-2xl border border-gray-100">
                                <div className="animate-spin w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full mx-auto mb-4"></div>
                                <p className="text-gray-500">Loading jobs...</p>
                            </div>
                        ) : error ? (
                            <div className="text-center py-12 bg-white rounded-2xl border border-red-100">
                                <p className="text-red-600 mb-4">{error}</p>
                                <button onClick={fetchJobs} className="text-blue-600 hover:text-blue-700 font-medium">
                                    Try again
                                </button>
                            </div>
                        ) : (
                            <div className="space-y-4">
                                {jobs.length > 0 ? (
                                    <>
                                        {jobs.map((job) => (
                                            <div key={job.id} className="flex items-center gap-3">
                                                <input
                                                    type="checkbox"
                                                    checked={selectedJobIds.has(job.id)}
                                                    onChange={() => toggleJobSelection(job.id)}
                                                    className="w-5 h-5 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                                />
                                                <div className="flex-1">
                                                    <JobCard
                                                        title={job.title}
                                                        company={job.company || job.companyName || "Unknown"}
                                                        location={job.location || "Remote"}
                                                        salary={job.salaryRange || "Not specified"}
                                                        type={job.employmentType || "Full-time"}
                                                        platform={job.source as "LinkedIn" | "Indeed" | "Glassdoor" | "Wellfound" || "LinkedIn"}
                                                        postedAt={job.postedAt || "Recently"}
                                                    />
                                                </div>
                                            </div>
                                        ))}

                                        {/* Pagination */}
                                        {totalPages > 1 && (
                                            <div className="flex items-center justify-center gap-4 mt-8">
                                                <button
                                                    onClick={() => setPage(p => Math.max(1, p - 1))}
                                                    disabled={page === 1}
                                                    className="flex items-center gap-1 px-4 py-2 rounded-lg bg-white border border-gray-200 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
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
                                                    className="flex items-center gap-1 px-4 py-2 rounded-lg bg-white border border-gray-200 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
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
                                            onClick={() => {
                                                setSelectedFilters({ type: [], location: [], experience: [], category: [] })
                                                setSearchQuery("")
                                            }}
                                            className="mt-4 text-blue-600 hover:text-blue-700 font-medium"
                                        >
                                            Clear all filters
                                        </button>
                                    </div>
                                )}
                            </div>
                        )}
                    </div>
                </div>
            </main>
        </div>
    )
}

function CheckIcon() {
    return (
        <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
        </svg>
    )
}
