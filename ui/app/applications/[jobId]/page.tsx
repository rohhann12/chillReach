"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { ArrowLeft, CheckCircle2, XCircle, Clock, AlertCircle, ExternalLink, RefreshCw } from "lucide-react"
import { useState, useEffect } from "react"
import { useRouter, useParams } from "next/navigation"
import Link from "next/link"
import { getJobDetail, getJobActions, getJobFilledFields, JobDetail, AgentAction, FilledField } from "@/lib/api"

export default function JobDetailPage() {
  const params = useParams()
  const router = useRouter()
  const jobId = params.jobId as string

  const [job, setJob] = useState<JobDetail | null>(null)
  const [actions, setActions] = useState<AgentAction[]>([])
  const [filledFields, setFilledFields] = useState<FilledField[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<"actions" | "fields">("actions")
  const [autoRefresh, setAutoRefresh] = useState(true)

  const fetchJobData = async () => {
    try {
      setError(null)
      const [jobData, actionsData, fieldsData] = await Promise.all([
        getJobDetail(jobId),
        getJobActions(jobId),
        getJobFilledFields(jobId)
      ])
      setJob(jobData)
      setActions(actionsData.actions)
      setFilledFields(fieldsData.fields)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job details")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchJobData()
  }, [jobId])

  // Auto-refresh if job is still running
  useEffect(() => {
    if (!autoRefresh || !job || (job.status !== "pending" && job.status !== "running")) {
      return
    }

    const interval = setInterval(() => {
      fetchJobData()
    }, 5000) // Refresh every 5 seconds

    return () => clearInterval(interval)
  }, [autoRefresh, job?.status, jobId])

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "success":
        return <CheckCircle2 className="w-5 h-5 text-green-500" />
      case "failed":
        return <XCircle className="w-5 h-5 text-red-500" />
      case "running":
        return <Clock className="w-5 h-5 text-blue-500 animate-spin" />
      case "pending":
        return <Clock className="w-5 h-5 text-gray-500" />
      case "partial":
        return <AlertCircle className="w-5 h-5 text-yellow-500" />
      default:
        return <Clock className="w-5 h-5 text-gray-500" />
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "success":
        return "bg-green-100 text-green-800 border-green-200"
      case "failed":
        return "bg-red-100 text-red-800 border-red-200"
      case "running":
        return "bg-blue-100 text-blue-800 border-blue-200"
      case "pending":
        return "bg-gray-100 text-gray-800 border-gray-200"
      case "partial":
        return "bg-yellow-100 text-yellow-800 border-yellow-200"
      default:
        return "bg-gray-100 text-gray-800 border-gray-200"
    }
  }

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp)
    return date.toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit"
    })
  }

  const formatActionType = (actionType: string) => {
    return actionType
      .split("_")
      .map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
      .join(" ")
  }

  if (loading) {
    return (
      <AppLayout>
        <div className="flex items-center justify-center h-64">
          <div className="text-center">
            <RefreshCw className="w-8 h-8 animate-spin mx-auto mb-4 text-gray-400" />
            <p className="text-gray-600">Loading job details...</p>
          </div>
        </div>
      </AppLayout>
    )
  }

  if (error || !job) {
    return (
      <AppLayout>
        <div className="max-w-4xl mx-auto p-6">
          <Link
            href="/applications"
            className="inline-flex items-center text-sm text-gray-600 hover:text-gray-900 mb-6"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Applications
          </Link>
          <div className="bg-red-50 border border-red-200 rounded-lg p-6">
            <div className="flex items-center mb-2">
              <XCircle className="w-5 h-5 text-red-500 mr-2" />
              <h2 className="text-lg font-semibold text-red-900">Error</h2>
            </div>
            <p className="text-red-700">{error || "Job not found"}</p>
          </div>
        </div>
      </AppLayout>
    )
  }

  return (
    <AppLayout>
      <div className="max-w-6xl mx-auto p-6">
        {/* Header */}
        <div className="mb-6">
          <Link
            href="/applications"
            className="inline-flex items-center text-sm text-gray-600 hover:text-gray-900 mb-4"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Applications
          </Link>
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900 mb-2">Job Application Details</h1>
              <div className="flex items-center gap-4 text-sm text-gray-600">
                <span>Job ID: {job.job_id}</span>
                {job.created_at && (
                  <span>Created: {formatTimestamp(job.created_at)}</span>
                )}
              </div>
            </div>
            <div className="flex items-center gap-3">
              {job.status === "running" || job.status === "pending" ? (
                <button
                  onClick={() => setAutoRefresh(!autoRefresh)}
                  className={`px-3 py-1.5 text-sm rounded-md border ${
                    autoRefresh
                      ? "bg-blue-50 text-blue-700 border-blue-200"
                      : "bg-gray-50 text-gray-700 border-gray-200"
                  }`}
                >
                  {autoRefresh ? "Auto-refresh: ON" : "Auto-refresh: OFF"}
                </button>
              ) : null}
              <button
                onClick={fetchJobData}
                className="px-3 py-1.5 text-sm rounded-md border bg-white text-gray-700 border-gray-200 hover:bg-gray-50 flex items-center gap-2"
              >
                <RefreshCw className="w-4 h-4" />
                Refresh
              </button>
            </div>
          </div>
        </div>

        {/* Status Card */}
        <div className="bg-white rounded-lg border border-gray-200 p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              {getStatusIcon(job.status)}
              <div>
                <h2 className="text-lg font-semibold text-gray-900">Status</h2>
                <p className="text-sm text-gray-600">Current application status</p>
              </div>
            </div>
            <span className={`px-3 py-1 rounded-md text-sm font-medium border ${getStatusColor(job.status)}`}>
              {job.status.toUpperCase()}
            </span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
            <div>
              <p className="text-xs text-gray-500 mb-1">Form URL</p>
              <a
                href={job.form_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-blue-600 hover:text-blue-800 flex items-center gap-1"
              >
                View Form <ExternalLink className="w-3 h-3" />
              </a>
            </div>
            <div>
              <p className="text-xs text-gray-500 mb-1">Fields Filled</p>
              <p className="text-sm font-medium text-gray-900">{job.fields_filled.length}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500 mb-1">Confirmation</p>
              <p className="text-sm font-medium text-gray-900">
                {job.confirmation_detected ? "Yes" : "No"}
              </p>
            </div>
            {job.completed_at && (
              <div>
                <p className="text-xs text-gray-500 mb-1">Completed</p>
                <p className="text-sm font-medium text-gray-900">
                  {formatTimestamp(job.completed_at)}
                </p>
              </div>
            )}
          </div>

          {job.error && (
            <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-md">
              <p className="text-sm font-medium text-red-900 mb-1">Error</p>
              <p className="text-sm text-red-700">{job.error}</p>
            </div>
          )}
        </div>

        {/* Tabs */}
        <div className="bg-white rounded-lg border border-gray-200">
          <div className="border-b border-gray-200">
            <nav className="flex -mb-px">
              <button
                onClick={() => setActiveTab("actions")}
                className={`px-6 py-3 text-sm font-medium border-b-2 ${
                  activeTab === "actions"
                    ? "border-blue-500 text-blue-600"
                    : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
                }`}
              >
                Agent Actions ({actions.length})
              </button>
              <button
                onClick={() => setActiveTab("fields")}
                className={`px-6 py-3 text-sm font-medium border-b-2 ${
                  activeTab === "fields"
                    ? "border-blue-500 text-blue-600"
                    : "border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300"
                }`}
              >
                Filled Fields ({filledFields.length})
              </button>
            </nav>
          </div>

          <div className="p-6">
            {activeTab === "actions" ? (
              <div className="space-y-4">
                {actions.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">
                    <AlertCircle className="w-12 h-12 mx-auto mb-4 text-gray-400" />
                    <p>No actions recorded yet</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {actions.map((action, index) => (
                      <div
                        key={action.id}
                        className="border border-gray-200 rounded-lg p-4 hover:bg-gray-50 transition-colors"
                      >
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-medium text-gray-500">
                              #{index + 1}
                            </span>
                            <span className="text-sm font-semibold text-gray-900">
                              {formatActionType(action.action_type)}
                            </span>
                            {action.status && (
                              <span
                                className={`px-2 py-0.5 rounded text-xs ${
                                  action.status === "SUCCESS"
                                    ? "bg-green-100 text-green-800"
                                    : action.status === "FAILED"
                                    ? "bg-red-100 text-red-800"
                                    : "bg-gray-100 text-gray-800"
                                }`}
                              >
                                {action.status}
                              </span>
                            )}
                          </div>
                          <span className="text-xs text-gray-500">
                            {formatTimestamp(action.timestamp)}
                          </span>
                        </div>

                        {action.field_name && (
                          <div className="mt-2 text-sm">
                            <span className="text-gray-600">Field: </span>
                            <span className="font-medium text-gray-900">{action.field_name}</span>
                            {action.field_value && (
                              <>
                                <span className="text-gray-600 ml-2">Value: </span>
                                <span className="text-gray-900">
                                  {action.field_value.length > 100
                                    ? `${action.field_value.substring(0, 100)}...`
                                    : action.field_value}
                                </span>
                              </>
                            )}
                          </div>
                        )}

                        {action.page_url && (
                          <div className="mt-1 text-xs text-gray-500">
                            URL: {action.page_url.length > 80 ? `${action.page_url.substring(0, 80)}...` : action.page_url}
                          </div>
                        )}

                        {action.page_section && (
                          <div className="mt-1 text-xs text-gray-500">
                            Section: {action.page_section}
                          </div>
                        )}

                        {action.error && (
                          <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700">
                            Error: {action.error}
                          </div>
                        )}

                        {action.action_data && (
                          <details className="mt-2">
                            <summary className="text-xs text-gray-500 cursor-pointer hover:text-gray-700">
                              View action data
                            </summary>
                            <pre className="mt-2 p-2 bg-gray-50 rounded text-xs overflow-x-auto">
                              {JSON.stringify(JSON.parse(action.action_data || "{}"), null, 2)}
                            </pre>
                          </details>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                {filledFields.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">
                    <AlertCircle className="w-12 h-12 mx-auto mb-4 text-gray-400" />
                    <p>No fields filled yet</p>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Field
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Label
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Value
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Source
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Confidence
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Time
                          </th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {filledFields.map((field) => (
                          <tr key={field.id} className="hover:bg-gray-50">
                            <td className="px-4 py-3 text-sm font-medium text-gray-900">
                              {field.field_name}
                            </td>
                            <td className="px-4 py-3 text-sm text-gray-600">
                              {field.field_label || "-"}
                            </td>
                            <td className="px-4 py-3 text-sm text-gray-900">
                              <div className="max-w-xs truncate" title={field.filled_value}>
                                {field.filled_value}
                              </div>
                            </td>
                            <td className="px-4 py-3 text-sm text-gray-600">
                              {field.source || "-"}
                            </td>
                            <td className="px-4 py-3 text-sm">
                              {field.confidence ? (
                                <span
                                  className={`px-2 py-1 rounded text-xs ${
                                    field.confidence === "high"
                                      ? "bg-green-100 text-green-800"
                                      : field.confidence === "medium"
                                      ? "bg-yellow-100 text-yellow-800"
                                      : "bg-gray-100 text-gray-800"
                                  }`}
                                >
                                  {field.confidence}
                                </span>
                              ) : (
                                "-"
                              )}
                            </td>
                            <td className="px-4 py-3 text-sm text-gray-500">
                              {formatTimestamp(field.timestamp)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
