"use client"

import { MapPin, Building2, Clock } from "lucide-react"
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
	onClick?: () => void
}

export function JobCard({ title, company, location, type, platform, postedAt, onClick }: JobCardProps) {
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
		<div
			onClick={onClick}
			className="grid grid-cols-[1fr_100px_100px_90px] items-center gap-4 w-full cursor-pointer"
		>
			{/* Job Info - flexible but with truncation */}
			<div className="flex items-center gap-4 min-w-0">
				<div className="w-11 h-11 bg-gray-100 rounded-lg flex items-center justify-center text-lg font-semibold text-gray-500 group-hover:bg-blue-50 group-hover:text-blue-600 transition-colors shrink-0">
					{company.charAt(0).toUpperCase()}
				</div>
				<div className="min-w-0 flex-1">
					<h3 className="font-semibold text-gray-900 group-hover:text-blue-600 transition-colors truncate">
						{title}
					</h3>
					<div className="flex items-center gap-1.5 text-sm text-gray-500 mt-0.5">
						<Building2 size={13} className="shrink-0" />
						<span className="truncate max-w-[160px]">{company}</span>
						<span className="text-gray-300 shrink-0">•</span>
						<MapPin size={13} className="shrink-0" />
						<span className="truncate">{location}</span>
					</div>
				</div>
			</div>

			{/* Type - fixed width */}
			<div className="flex justify-center">
				<Badge variant="secondary" className="bg-gray-100 text-gray-600 border-0 font-normal text-xs whitespace-nowrap">
					{type}
				</Badge>
			</div>

			{/* Posted Date - fixed width */}
			<div className="flex items-center justify-center gap-1.5 text-sm text-gray-500">
				<Clock size={13} className="shrink-0" />
				<span className="truncate">{postedAt}</span>
			</div>

			{/* Platform - fixed width */}
			<div className="flex justify-center">
				<Badge variant="outline" className={`px-2.5 py-1 text-xs ${getPlatformColor(platform)} border`}>
					{platform}
				</Badge>
			</div>
		</div>
	)
}
