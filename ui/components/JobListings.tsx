"use client"

import { JobCard } from "./JobCard"

const MOCK_JOBS = [
    {
        title: "Senior Frontend Engineer",
        company: "Vercel",
        location: "Remote",
        salary: "$160k - $210k",
        type: "Full-time",
        platform: "LinkedIn",
        postedAt: "2h ago"
    },
    {
        title: "Product Designer",
        company: "Linear",
        location: "San Francisco, CA",
        salary: "$140k - $190k",
        type: "Full-time",
        platform: "Wellfound",
        postedAt: "4h ago"
    },
    {
        title: "Software Engineer",
        company: "Airbnb",
        location: "Remote",
        salary: "$170k - $240k",
        type: "Contract",
        platform: "Indeed",
        postedAt: "6h ago"
    },
    {
        title: "Growth Marketing Manager",
        company: "Notion",
        location: "New York, NY",
        salary: "$130k - $180k",
        type: "Full-time",
        platform: "LinkedIn",
        postedAt: "8h ago"
    },
    {
        title: "Backend Developer",
        company: "Stripe",
        location: "Dublin, Ireland",
        salary: "€90k - €120k",
        type: "Full-time",
        platform: "Glassdoor",
        postedAt: "12h ago"
    },
    {
        title: "DevOps Engineer",
        company: "Netflix",
        location: "Los Gatos, CA",
        salary: "$190k - $280k",
        type: "Full-time",
        platform: "LinkedIn",
        postedAt: "1d ago"
    }
] as const

export function JobListings() {
    return (
        <div className="w-full max-w-6xl mx-auto px-4 mt-12 pb-20">
            <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-semibold text-[#0f172a]">Recommended for you</h2>
                <button className="text-sm text-blue-600 hover:text-blue-700 font-medium">
                    View all jobs
                </button>
            </div>

            <div className="flex flex-col gap-4">
                {MOCK_JOBS.map((job, index) => (
                    <JobCard key={index} {...job} />
                ))}
            </div>
        </div>
    )
}
