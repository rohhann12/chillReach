"use client"

interface ApplicationCardProps {
  title: string
  company: string
  location: string
  type: string
  experience: string
  status: "Applied" | "Interview" | "Screening" | "Assessment" | "Offering" | "Rejected"
  timeAgo: string
  logo?: string
  logoColor?: string
}

export function ApplicationCard({
  title,
  company,
  location,
  type,
  experience,
  status,
  timeAgo,
  logo,
  logoColor = "bg-gradient-to-br from-purple-500 to-pink-500"
}: ApplicationCardProps) {
  const getStatusColor = (s: string) => {
    switch (s) {
      case "Applied":
        return "text-green-600 bg-green-50"
      case "Interview":
        return "text-blue-600 bg-blue-50"
      case "Screening":
        return "text-orange-600 bg-orange-50"
      case "Assessment":
        return "text-purple-600 bg-purple-50"
      case "Offering":
        return "text-emerald-600 bg-emerald-50"
      case "Rejected":
        return "text-red-600 bg-red-50"
      default:
        return "text-gray-600 bg-gray-50"
    }
  }

  return (
    <div className="bg-white rounded-2xl p-5 border border-gray-100 hover:shadow-md transition-shadow">
      <div className="flex items-start gap-4 mb-4">
        <div className={`w-12 h-12 rounded-xl ${logoColor} flex items-center justify-center text-white font-bold`}>
          {logo || company.charAt(0)}
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-gray-900 truncate">{title}</h3>
          <p className="text-sm text-gray-500">{company} • {location}</p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 mb-4">
        <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
          {type}
        </span>
        <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
          Onsite
        </span>
        <span className="px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
          {experience}
        </span>
      </div>

      <div className="flex items-center justify-between">
        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(status)}`}>
          {status}
        </span>
        <span className="text-xs text-gray-400">{timeAgo}</span>
      </div>
    </div>
  )
}
