"use client"

import { AppLayout } from "@/components/app/AppLayout"
import {
  CompletedApplicationCard,
  AIDetailsModal,
  CompletedApplicationData,
  ApplicationStatus
} from "@/components/app/CompletedApplicationCard"
import { Search, CheckCircle2, XCircle, Clock, X, ChevronDown, ChevronRight, Calendar } from "lucide-react"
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

interface DateGroupProps {
  date: string
  applications: CompletedApplicationData[]
  isExpanded: boolean
  onToggle: () => void
  onViewDetails: (app: CompletedApplicationData) => void
  onStatusChange: (id: string, status: ApplicationStatus) => void
}

function DateGroup({ date, applications, isExpanded, onToggle, onViewDetails, onStatusChange }: DateGroupProps) {
  const completedCount = applications.filter(a => a.status === "completed").length
  const failedCount = applications.filter(a => a.status === "failed").length
  const inProgressCount = applications.filter(a => a.status === "in_progress").length

  return (
    <div className="mb-3">
      {/* Date Header */}
      <button
        onClick={onToggle}
        className="w-full flex items-center justify-between p-3 bg-white border border-gray-100 rounded-xl hover:bg-gray-50 transition-colors"
      >
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-gray-100 rounded-lg flex items-center justify-center">
            <Calendar className="w-4 h-4 text-gray-600" />
          </div>
          <div className="text-left">
            <h3 className="font-semibold text-gray-900 text-sm">{date}</h3>
            <p className="text-xs text-gray-500">{applications.length} application{applications.length !== 1 ? "s" : ""}</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Status Summary Badges */}
          <div className="hidden sm:flex items-center gap-1.5">
            {completedCount > 0 && (
              <span className="flex items-center gap-1 px-2 py-0.5 bg-green-50 text-green-600 rounded-full text-xs font-medium">
                <CheckCircle2 className="w-3 h-3" />
                {completedCount}
              </span>
            )}
            {inProgressCount > 0 && (
              <span className="flex items-center gap-1 px-2 py-0.5 bg-blue-50 text-blue-600 rounded-full text-xs font-medium">
                <Clock className="w-3 h-3" />
                {inProgressCount}
              </span>
            )}
            {failedCount > 0 && (
              <span className="flex items-center gap-1 px-2 py-0.5 bg-red-50 text-red-600 rounded-full text-xs font-medium">
                <XCircle className="w-3 h-3" />
                {failedCount}
              </span>
            )}
          </div>

          {/* Expand/Collapse Icon */}
          {isExpanded ? (
            <ChevronDown className="w-5 h-5 text-gray-400" />
          ) : (
            <ChevronRight className="w-5 h-5 text-gray-400" />
          )}
        </div>
      </button>

      {/* Applications List */}
      {isExpanded && (
        <div className="mt-2 ml-6 border-l-2 border-gray-100 pl-4">
          <div className="flex flex-col gap-2">
            {applications.map((application) => (
              <CompletedApplicationCard
                key={application.id}
                application={application}
                onViewDetails={onViewDetails}
                onStatusChange={onStatusChange}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function formatDateKey(dateStr: string): string {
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
      weekday: "long",
      month: "short",
      day: "numeric",
      year: date.getFullYear() !== today.getFullYear() ? "numeric" : undefined
    })
  }
}

function getDateKey(dateStr: string): string {
  const date = new Date(dateStr)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

export default function ApplicationsPage() {
  const [applications, setApplications] = useState<CompletedApplicationData[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedApplication, setSelectedApplication] = useState<CompletedApplicationData | null>(null)
  const [expandedDates, setExpandedDates] = useState<Set<string>>(new Set())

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
        setApplications(mappedApps)

        // Expand today's section by default
        const todayKey = getDateKey(new Date().toISOString())
        setExpandedDates(new Set([todayKey]))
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

  // Group applications by date
  const groupedApplications = useMemo(() => {
    const groups: Record<string, CompletedApplicationData[]> = {}

    filteredApplications.forEach(app => {
      const dateKey = getDateKey(app.createdAt || new Date().toISOString())
      if (!groups[dateKey]) {
        groups[dateKey] = []
      }
      groups[dateKey].push(app)
    })

    // Sort dates in descending order (most recent first)
    const sortedDates = Object.keys(groups).sort((a, b) => b.localeCompare(a))

    return sortedDates.map(dateKey => ({
      dateKey,
      displayDate: formatDateKey(groups[dateKey][0].createdAt || new Date().toISOString()),
      applications: groups[dateKey].sort((a, b) =>
        new Date(b.createdAt || 0).getTime() - new Date(a.createdAt || 0).getTime()
      )
    }))
  }, [filteredApplications])

  const toggleDate = (dateKey: string) => {
    setExpandedDates(prev => {
      const next = new Set(prev)
      if (next.has(dateKey)) {
        next.delete(dateKey)
      } else {
        next.add(dateKey)
      }
      return next
    })
  }

  const expandAll = () => {
    setExpandedDates(new Set(groupedApplications.map(g => g.dateKey)))
  }

  const collapseAll = () => {
    setExpandedDates(new Set())
  }

  const stats = {
    total: applications.length,
    completed: applications.filter(a => a.status === "completed").length,
    inProgress: applications.filter(a => a.status === "in_progress").length,
    failed: applications.filter(a => a.status === "failed").length
  }

  return (
    <AppLayout>
      <div className="max-w-6xl">
        {/* Page Header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Applications</h1>
          <p className="text-gray-500 mt-1">Track your auto-applied job applications</p>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-3 gap-4 mb-6">
          <div className="bg-white rounded-2xl p-4 border border-gray-100">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gray-100 rounded-xl flex items-center justify-center">
                <Clock className="w-5 h-5 text-gray-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{stats.total}</p>
                <p className="text-xs text-gray-500">Total Applied</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl p-4 border border-gray-100">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-green-50 rounded-xl flex items-center justify-center">
                <CheckCircle2 className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{stats.completed}</p>
                <p className="text-xs text-gray-500">Completed</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl p-4 border border-gray-100">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-red-50 rounded-xl flex items-center justify-center">
                <XCircle className="w-5 h-5 text-red-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{stats.failed}</p>
                <p className="text-xs text-gray-500">Failed</p>
              </div>
            </div>
          </div>
        </div>

        {/* Search Bar */}
        <div className="bg-white rounded-2xl p-4 border border-gray-100 mb-6">
          <div className="flex items-center gap-3 px-4 py-2 bg-gray-50 rounded-xl">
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

        {/* Expand/Collapse Controls */}
        {groupedApplications.length > 0 && (
          <div className="flex items-center justify-end mb-6 gap-2">
            <button
              onClick={expandAll}
              className="text-xs text-gray-500 hover:text-gray-700 px-2 py-1"
            >
              Expand All
            </button>
            <span className="text-gray-300">|</span>
            <button
              onClick={collapseAll}
              className="text-xs text-gray-500 hover:text-gray-700 px-2 py-1"
            >
              Collapse All
            </button>
          </div>
        )}

        {/* Applications List Grouped by Date */}
        {loading ? (
          <div className="text-center py-12 bg-white rounded-2xl border border-gray-100">
            <div className="animate-spin w-8 h-8 border-4 border-[#c5f82a] border-t-transparent rounded-full mx-auto mb-4"></div>
            <p className="text-gray-500">Loading applications...</p>
          </div>
        ) : groupedApplications.length > 0 ? (
          <div className="flex flex-col">
            {groupedApplications.map(({ dateKey, displayDate, applications }) => (
              <DateGroup
                key={dateKey}
                date={displayDate}
                applications={applications}
                isExpanded={expandedDates.has(dateKey)}
                onToggle={() => toggleDate(dateKey)}
                onViewDetails={setSelectedApplication}
                onStatusChange={handleStatusChange}
              />
            ))}
          </div>
        ) : (
          <div className="text-center py-12 bg-white rounded-2xl border border-gray-100">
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
