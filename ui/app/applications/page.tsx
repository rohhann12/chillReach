"use client"

import { AppLayout } from "@/components/app/AppLayout"
import {
  AIDetailsModal,
  CompletedApplicationData,
  ApplicationStatus
} from "@/components/app/CompletedApplicationCard"
import { Search, CheckCircle2, XCircle, Clock, X, MapPin } from "lucide-react"
import { useState, useEffect, useMemo } from "react"
import { updateApplicationStatus, getApplications, ApplicationData } from "@/lib/api"
import { toast } from "sonner"

// Convert API response to CompletedApplicationData format
function mapApplicationData(app: ApplicationData): CompletedApplicationData {
  return {
    id: app.id,
    title: app.title,
    company: app.company,
    location: app.location,
    status: app.status,
    result: app.result,
    appliedAt: app.appliedAt,
    createdAt: app.createdAt,
  }
}

function getStatusColor(status: ApplicationStatus) {
  switch (status) {
    case "completed":
      return "bg-green-50 text-green-600"
    case "failed":
      return "bg-red-50 text-red-600"
    case "in_progress":
      return "bg-blue-50 text-blue-600"
    default:
      return "bg-gray-50 text-gray-600"
  }
}

function getStatusIcon(status: ApplicationStatus) {
  switch (status) {
    case "completed":
      return <CheckCircle2 className="w-4 h-4" />
    case "failed":
      return <XCircle className="w-4 h-4" />
    case "in_progress":
      return <Clock className="w-4 h-4" />
    default:
      return null
  }
}

function getStatusLabel(status: ApplicationStatus) {
  switch (status) {
    case "completed":
      return "Completed"
    case "failed":
      return "Failed"
    case "in_progress":
      return "Pending"
    default:
      return status
  }
}

function formatDate(dateStr: string): string {
  const date = new Date(dateStr)
  const today = new Date()
  const yesterday = new Date(today)
  yesterday.setDate(yesterday.getDate() - 1)

  const dateOnly = new Date(date.getFullYear(), date.getMonth(), date.getDate())
  const todayOnly = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  const yesterdayOnly = new Date(yesterday.getFullYear(), yesterday.getMonth(), yesterday.getDate())

  if (dateOnly.getTime() === todayOnly.getTime()) {
    return "Today"
  } else if (dateOnly.getTime() === yesterdayOnly.getTime()) {
    return "Yesterday"
  } else {
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: date.getFullYear() !== today.getFullYear() ? "numeric" : undefined
    })
  }
}

export default function ApplicationsPage() {
  const [applications, setApplications] = useState<CompletedApplicationData[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedApplication, setSelectedApplication] = useState<CompletedApplicationData | null>(null)

  const handleStatusChange = async (applicationId: string, newStatus: ApplicationStatus) => {
    try {
      await updateApplicationStatus(applicationId, newStatus)
      setApplications(prev =>
        prev.map(app =>
          app.id === applicationId ? { ...app, status: newStatus } : app
        )
      )
      toast.success("Status updated", { description: `Application marked as ${newStatus.replace("_", " ")}` })
    } catch (error) {
      console.error("Failed to update status:", error)
      toast.error("Failed to update status", { description: "Please try again" })
    }
  }

  useEffect(() => {
    const fetchApplications = async () => {
      setLoading(true)
      try {
        const response = await getApplications(1, 100)
        const mappedApps = response.applications.map(mapApplicationData)
        setApplications(mappedApps.sort((a, b) =>
          new Date(b.createdAt || 0).getTime() - new Date(a.createdAt || 0).getTime()
        ))
      } catch (error) {
        console.error("Failed to fetch applications:", error)
        setApplications([])
      } finally {
        setLoading(false)
      }
    }

    fetchApplications()
  }, [])

  const filteredApplications = useMemo(() => {
    return applications.filter(app => {
      if (searchQuery) {
        const query = searchQuery.toLowerCase()
        return (
          app.title.toLowerCase().includes(query) ||
          app.company.toLowerCase().includes(query)
        )
      }
      return true
    })
  }, [applications, searchQuery])

  const stats = {
    total: applications.length,
    completed: applications.filter(a => a.status === "completed").length,
    inProgress: applications.filter(a => a.status === "in_progress").length,
    failed: applications.filter(a => a.status === "failed").length
  }

  return (
    <AppLayout>
      <div className="w-full h-screen flex flex-col">
        {/* Page Header */}
        <div className="flex items-center justify-between px-6 py-4 flex-shrink-0">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Applications</h1>
            <p className="text-gray-500 mt-1">{filteredApplications.length} application{filteredApplications.length !== 1 ? "s" : ""} applied</p>
          </div>
        </div>

        {/* Search Bar */}
        <div className="bg-white p-3 border-b border-gray-100 px-6 flex-shrink-0">
          <div className="flex items-center gap-3 px-4 py-2 bg-gray-50 rounded-lg">
            <Search className="w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search by job title or company..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="flex-1 bg-transparent outline-none text-gray-700 placeholder-gray-400"
            />
            {searchQuery && (
              <button onClick={() => setSearchQuery("")} className="p-1 hover:bg-gray-200 rounded-full">
                <X className="w-4 h-4 text-gray-400" />
              </button>
            )}
          </div>
        </div>

        {/* Applications Table */}
        {loading ? (
          <div className="text-center py-12 bg-white flex-1">
            <div className="animate-spin w-8 h-8 border-4 border-[#c5f82a] border-t-transparent rounded-full mx-auto mb-4"></div>
            <p className="text-gray-500">Loading applications...</p>
          </div>
        ) : filteredApplications.length > 0 ? (
          <>
            <div className="bg-white flex-1 overflow-hidden flex flex-col">
              {/* Column Headers */}
              <div className="px-6 py-3 bg-gray-50 border-b border-gray-100 flex items-center gap-4 text-xs font-semibold text-gray-600 uppercase tracking-wider flex-shrink-0 sticky top-0">
                <div className="w-64 flex-shrink-0">Job Title</div>
                <div className="w-40 flex-shrink-0">Company</div>
                <div className="w-32 flex-shrink-0">Location</div>
                <div className="w-24 flex-shrink-0">Status</div>
                <div className="w-24 flex-shrink-0">Applied</div>
              </div>

              {/* Application Rows */}
              <div className="overflow-x-auto flex-1">
                <div className="divide-y divide-gray-100 min-w-max">
                  {filteredApplications.map((app) => (
                    <div
                      key={app.id}
                      className="px-6 py-3 flex items-center gap-4 hover:bg-gray-50 transition-colors cursor-pointer"
                      onClick={() => setSelectedApplication(app)}
                    >
                      <div className="w-64 flex-shrink-0">
                        <button
                          onClick={(e) => {
                            e.stopPropagation()
                            setSelectedApplication(app)
                          }}
                          className="font-semibold text-gray-900 hover:text-[#c5f82a] transition-colors text-left truncate block text-sm w-full"
                          title={app.title}
                        >
                          {app.title}
                        </button>
                      </div>

                      <div className="w-40 flex-shrink-0">
                        <span className="text-gray-900 text-sm truncate block">{app.company || "Unknown"}</span>
                      </div>

                      <div className="w-32 flex-shrink-0">
                        <div className="flex items-center gap-1 text-gray-600 text-sm">
                          <MapPin className="w-3 h-3 flex-shrink-0" />
                          <span className="truncate">{app.location || "Remote"}</span>
                        </div>
                      </div>

                      <div className="w-24 flex-shrink-0">
                        <div className={`flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium w-fit ${getStatusColor(app.status)}`}>
                          {getStatusIcon(app.status)}
                          <span>{getStatusLabel(app.status)}</span>
                        </div>
                      </div>

                      <div className="w-24 flex-shrink-0">
                        <span className="text-gray-600 text-sm">{formatDate(app.createdAt || new Date().toISOString())}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        ) : (
          <div className="text-center py-12 bg-white flex-1 flex flex-col items-center justify-center">
            <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center mx-auto mb-4">
              <Search className="w-8 h-8 text-gray-400" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900">No applications found</h3>
            <p className="text-gray-500 mt-2">
              {searchQuery
                ? "Try adjusting your search query."
                : "Start applying to jobs to see them here."}
            </p>
          </div>
        )}
      </div>

      {/* AI Details Modal */}
      {selectedApplication && (
        <AIDetailsModal
          application={selectedApplication}
          isOpen={!!selectedApplication}
          onClose={() => setSelectedApplication(null)}
        />
      )}
    </AppLayout>
  )
}
