"use client"

interface ApplicationCardProps {
  title: string
  company: string
  location: string
  type: string
  experience: string
  status: "Applied" | "Interview" | "Screening" | "Assessment" | "Offering" | "Rejected" | "Pending" | "Failed"
  timeAgo: string
  logo?: string
  logoColor?: string
  error?: string
  onErrorClick?: () => void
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
  logoColor = "bg-gradient-to-br from-purple-500 to-pink-500",
  error,
  onErrorClick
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
      case "Pending":
        return "text-yellow-600 bg-yellow-50"
      case "Failed":
        return "text-red-600 bg-red-50"
      default:
        return "text-gray-600 bg-gray-50"
    }
  }

  const truncateError = (errorText: string, maxLength: number = 40) => {
    if (errorText.length <= maxLength) return errorText
    return errorText.substring(0, maxLength) + "..."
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

      {status === "Failed" && error ? (
        <div className="mb-3">
          <button
            onClick={onErrorClick}
            className="w-full text-left p-3 bg-red-50 border border-red-200 rounded-lg hover:bg-red-100 transition-colors"
          >
            <p className="text-xs font-medium text-red-900 mb-1">Error:</p>
            <p className="text-xs text-red-700 truncate">{truncateError(error)}</p>
            <p className="text-xs text-red-600 mt-1 font-medium">Click to view full details</p>
          </button>
        </div>
      ) : null}

      <div className="flex items-center justify-between">
        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(status)}`}>
          {status}
        </span>
        <span className="text-xs text-gray-400">{timeAgo}</span>
      </div>
    </div>
  )
}
