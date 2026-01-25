"use client"

import { MapPin, Building2, Banknote, Clock, ArrowUpRight } from "lucide-react"
import { Badge } from "@/components/ui/badge"

interface JobCardProps {
    title: string
    company: string
    location: string
    salary: string
    type: string
    platform: "LinkedIn" | "Indeed" | "Glassdoor" | "Wellfound"
    postedAt: string
    logo?: string
}

export function JobCard({ title, company, location, salary, type, platform, postedAt }: JobCardProps) {
    const getPlatformColor = (p: string) => {
        switch (p) {
            case "LinkedIn": return "text-[#0077b5] bg-[#0077b5]/10 border-[#0077b5]/20"
            case "Indeed": return "text-[#2164f3] bg-[#2164f3]/10 border-[#2164f3]/20"
            case "Glassdoor": return "text-[#0caa41] bg-[#0caa41]/10 border-[#0caa41]/20"
            case "Wellfound": return "text-[#c93a3a] bg-[#c93a3a]/10 border-[#c93a3a]/20"
            default: return "text-gray-600 bg-gray-100 border-gray-200"
        }
    }

    return (
        <div className="group relative bg-white border border-gray-200 hover:border-blue-300 p-4 rounded-xl transition-all duration-200 hover:shadow-md flex items-center justify-between gap-6">
            <div className="flex items-center gap-4 min-w-[300px]">
                <div className="w-12 h-12 bg-gray-50 rounded-lg flex items-center justify-center text-xl font-bold text-gray-400 group-hover:bg-blue-50 group-hover:text-blue-500 transition-colors shrink-0">
                    {company.charAt(0)}
                </div>
                <div>
                    <h3 className="font-semibold text-gray-900 group-hover:text-blue-600 transition-colors">
                        {title}
                    </h3>
                    <div className="flex items-center gap-2 text-sm text-gray-500">
                        <Building2 size={14} />
                        <span>{company}</span>
                        <span className="text-gray-300">•</span>
                        <MapPin size={14} />
                        <span>{location}</span>
                    </div>
                </div>
            </div>

            <div className="flex items-center gap-8 flex-1">
                <div className="flex items-center gap-1.5 min-w-[120px]">
                    <Banknote size={16} className="text-gray-400" />
                    <span className="text-sm font-medium text-gray-700">{salary}</span>
                </div>
                <div className="flex items-center gap-3">
                    <Badge variant="secondary" className="bg-gray-100 text-gray-600 border-0 font-normal">
                        {type}
                    </Badge>
                    <div className="flex items-center gap-1.5 text-sm text-gray-500">
                        <Clock size={14} />
                        {postedAt}
                    </div>
                </div>
            </div>

            <div className="flex items-center gap-4">
                <Badge variant="outline" className={`px-2 py-1 ${getPlatformColor(platform)} border hover:bg-transparent`}>
                    {platform}
                </Badge>
                <button className="h-9 px-4 rounded-lg bg-gray-900 text-white text-sm font-medium hover:bg-blue-600 transition-colors flex items-center gap-2 opacity-0 group-hover:opacity-100 translate-x-2 group-hover:translate-x-0 transform duration-200">
                    Apply
                    <ArrowUpRight size={14} />
                </button>
            </div>
        </div>
    )
}
