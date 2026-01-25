"use client"

import { Navigation } from "@/components/Navigation"
import { JobCard } from "@/components/JobCard"
import { Search, Filter, Sparkles } from "lucide-react"
import { useState } from "react"

// Mock Data
interface Job {
    title: string
    company: string
    location: string
    salary: string
    type: string
    platform: "LinkedIn" | "Indeed" | "Glassdoor" | "Wellfound"
    postedAt: string
    category: string
    experience: string
}

const JOBS: Job[] = [
    {
        title: "Senior Frontend Engineer",
        company: "Vercel",
        location: "Remote",
        salary: "$160k - $210k",
        type: "Full-time",
        platform: "LinkedIn",
        postedAt: "2h ago",
        category: "Engineering",
        experience: "Senior"
    },
    {
        title: "Product Designer",
        company: "Linear",
        location: "San Francisco, CA",
        salary: "$140k - $190k",
        type: "Full-time",
        platform: "Wellfound",
        postedAt: "4h ago",
        category: "Design",
        experience: "Mid-Level"
    },
    {
        title: "Software Engineer",
        company: "Airbnb",
        location: "Remote",
        salary: "$170k - $240k",
        type: "Contract",
        platform: "Indeed",
        postedAt: "6h ago",
        category: "Engineering",
        experience: "Mid-Level"
    },
    {
        title: "Growth Marketing Manager",
        company: "Notion",
        location: "New York, NY",
        salary: "$130k - $180k",
        type: "Full-time",
        platform: "LinkedIn",
        postedAt: "8h ago",
        category: "Marketing",
        experience: "Senior"
    },
    {
        title: "Backend Developer",
        company: "Stripe",
        location: "Dublin, Ireland",
        salary: "€90k - €120k",
        type: "Full-time",
        platform: "Glassdoor",
        postedAt: "12h ago",
        category: "Engineering",
        experience: "Mid-Level"
    },
    {
        title: "DevOps Engineer",
        company: "Netflix",
        location: "Los Gatos, CA",
        salary: "$190k - $280k",
        type: "Full-time",
        platform: "LinkedIn",
        postedAt: "1d ago",
        category: "Engineering",
        experience: "Senior"
    },
    {
        title: "Junior Web Developer",
        company: "StartUp Inc",
        location: "Austin, TX",
        salary: "$80k - $100k",
        type: "Full-time",
        platform: "Indeed",
        postedAt: "2d ago",
        category: "Engineering",
        experience: "Entry"
    },
    {
        title: "UX Researcher",
        company: "Spotify",
        location: "New York, NY",
        salary: "$120k - $160k",
        type: "Full-time",
        platform: "LinkedIn",
        postedAt: "3d ago",
        category: "Design",
        experience: "Mid-Level"
    }
]

const FILTERS = {
    type: ["Full-time", "Part-time", "Contract", "Freelance"],
    location: ["Remote", "On-site", "Hybrid"],
    experience: ["Entry", "Mid-Level", "Senior", "Lead"],
    category: ["Engineering", "Design", "Marketing", "Sales", "Product"]
}

export default function JobsPage() {
    const [selectedFilters, setSelectedFilters] = useState({
        type: [] as string[],
        location: [] as string[],
        experience: [] as string[],
        category: [] as string[]
    })
    const [searchQuery, setSearchQuery] = useState("")

    const toggleFilter = (category: keyof typeof selectedFilters, value: string) => {
        setSelectedFilters(prev => {
            const current = prev[category]
            const updated = current.includes(value)
                ? current.filter(item => item !== value)
                : [...current, value]
            return { ...prev, [category]: updated }
        })
    }

    const filteredJobs = JOBS.filter(job => {
        const matchesSearch = job.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
            job.company.toLowerCase().includes(searchQuery.toLowerCase())

        const matchesType = selectedFilters.type.length === 0 || selectedFilters.type.includes(job.type)
        const matchesLocation = selectedFilters.location.length === 0 ||
            (job.location === "Remote" && selectedFilters.location.includes("Remote")) ||
            (job.location !== "Remote" && selectedFilters.location.includes("On-site"))
        const matchesExperience = selectedFilters.experience.length === 0 || selectedFilters.experience.includes(job.experience)
        const matchesCategory = selectedFilters.category.length === 0 || selectedFilters.category.includes(job.category)

        return matchesSearch && matchesType && matchesLocation && matchesExperience && matchesCategory
    })

    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-7xl mx-auto px-4">
                <div className="flex items-center justify-between mb-8">
                    <h1 className="text-3xl font-bold text-[#0f172a]">Find Your Next Role</h1>
                    <div className="flex items-center gap-4">
                        <button className="flex items-center gap-2 px-4 py-2 bg-[#0f172a] text-white rounded-lg hover:bg-[#0f172a]/90 transition-colors font-medium">
                            <Sparkles className="w-4 h-4" />
                            Auto Apply
                        </button>
                        <div className="text-gray-500">
                            Showing {filteredJobs.length} jobs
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
                                placeholder="Job title or company..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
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
                        <div className="space-y-4">
                            {filteredJobs.length > 0 ? (
                                filteredJobs.map((job, index) => (
                                    <JobCard
                                        key={index}
                                        title={job.title}
                                        company={job.company}
                                        location={job.location}
                                        salary={job.salary}
                                        type={job.type}
                                        platform={job.platform}
                                        postedAt={job.postedAt}
                                    />
                                ))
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
