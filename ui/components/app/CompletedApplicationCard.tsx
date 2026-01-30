"use client"

import { CheckCircle2, XCircle, Zap, Building2, Clock, ChevronDown, ExternalLink } from "lucide-react"
import { useState, useRef, useEffect } from "react"
import Link from "next/link"

export type ApplicationStatus = "pending" | "in_progress" | "completed" | "failed"
export type ApplicationResult = "success" | "failure" | null

export interface CompletedApplicationData {
  id: string
  title: string
  company: string
  location?: string
  status: ApplicationStatus
  result: ApplicationResult
  appliedAt?: string
  createdAt?: string
  aiGeneratedDetails?: {
    coverLetter?: string
    answers?: Record<string, string>
    customizations?: string[]
  }
}

interface CompletedApplicationCardProps {
  application: CompletedApplicationData
  onViewDetails: (application: CompletedApplicationData) => void
  onStatusChange?: (applicationId: string, newStatus: ApplicationStatus) => void
}

const STATUS_OPTIONS: { value: ApplicationStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "in_progress", label: "In Progress" },
  { value: "completed", label: "Completed" },
  { value: "failed", label: "Failed" },
]

export function CompletedApplicationCard({ application, onViewDetails, onStatusChange }: CompletedApplicationCardProps) {
  const [showStatusDropdown, setShowStatusDropdown] = useState(false)
  const [currentStatus, setCurrentStatus] = useState(application.status)
  const statusRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (statusRef.current && !statusRef.current.contains(event.target as Node)) {
        setShowStatusDropdown(false)
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  const getLogoColor = (company: string) => {
    const colors = [
      "bg-gradient-to-br from-blue-500 to-blue-600",
      "bg-gradient-to-br from-purple-500 to-pink-500",
      "bg-gradient-to-br from-green-500 to-teal-500",
      "bg-gradient-to-br from-orange-500 to-red-500",
      "bg-gradient-to-br from-indigo-500 to-purple-500"
    ]
    const index = company.charCodeAt(0) % colors.length
    return colors[index]
  }

  const getStatusConfig = (status: ApplicationStatus) => {
    switch (status) {
      case "completed":
        return { label: "Completed", className: "text-green-600 bg-green-50 border-green-100 hover:bg-green-100" }
      case "in_progress":
        return { label: "In Progress", className: "text-blue-600 bg-blue-50 border-blue-100 hover:bg-blue-100" }
      case "failed":
        return { label: "Failed", className: "text-red-600 bg-red-50 border-red-100 hover:bg-red-100" }
      case "pending":
      default:
        return { label: "Pending", className: "text-gray-600 bg-gray-50 border-gray-100 hover:bg-gray-100" }
    }
  }

  const handleStatusChange = (newStatus: ApplicationStatus) => {
    setCurrentStatus(newStatus)
    setShowStatusDropdown(false)
    if (onStatusChange) {
      onStatusChange(application.id, newStatus)
    }
  }

  const statusConfig = getStatusConfig(currentStatus)

  return (
    <div className="bg-white border border-gray-100 hover:border-gray-200 rounded-xl px-4 py-3 transition-all hover:shadow-sm">
      <div className="flex items-center gap-4">
        {/* Company Logo */}
        <div className={`w-10 h-10 rounded-lg ${getLogoColor(application.company)} flex items-center justify-center text-white font-semibold text-sm flex-shrink-0`}>
          {application.company.charAt(0).toUpperCase()}
        </div>

        {/* Job Title & Company */}
        <div className="flex-1 min-w-0 max-w-[200px]">
          <h3 className="font-medium text-gray-900 text-sm truncate" title={application.title}>
            {application.title}
          </h3>
          <p className="text-xs text-gray-500 truncate" title={application.company}>
            {application.company}
          </p>
        </div>

        {/* Location - Hidden on mobile */}
        <div className="hidden md:block w-28 flex-shrink-0">
          <p className="text-xs text-gray-500 truncate" title={application.location || "Remote"}>
            {application.location || "Remote"}
          </p>
        </div>

        {/* Status Badge with Dropdown */}
        <div className="w-32 flex-shrink-0 relative" ref={statusRef}>
          <button
            onClick={() => setShowStatusDropdown(!showStatusDropdown)}
            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium border cursor-pointer transition-colors ${statusConfig.className}`}
          >
            {statusConfig.label}
            <ChevronDown className="w-3 h-3" />
          </button>

          {showStatusDropdown && (
            <div className="absolute left-0 top-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg py-1 z-20 min-w-[130px]">
              {STATUS_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  onClick={() => handleStatusChange(option.value)}
                  className={`flex items-center w-full px-3 py-2 text-xs transition-colors ${
                    currentStatus === option.value
                      ? "bg-gray-50 font-medium text-gray-900"
                      : "text-gray-700 hover:bg-gray-50"
                  }`}
                >
                  <span className={`w-2 h-2 rounded-full mr-2 ${
                    option.value === "completed" ? "bg-green-500" :
                    option.value === "in_progress" ? "bg-blue-500" :
                    option.value === "failed" ? "bg-red-500" : "bg-gray-400"
                  }`} />
                  {option.label}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Applied Date */}
        <div className="hidden sm:flex items-center gap-1.5 w-28 flex-shrink-0 text-gray-400">
          <Clock className="w-3.5 h-3.5" />
          <span className="text-xs truncate">{application.appliedAt || "Just now"}</span>
        </div>

        {/* Actions - Inline buttons */}
        <div className="flex items-center gap-2 flex-shrink-0">
          <Link
            href={`/applications/${application.id}`}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-50 border border-blue-200 rounded-full text-xs font-medium text-blue-700 transition-all hover:bg-blue-100 hover:shadow-sm"
          >
            <ExternalLink className="w-3.5 h-3.5" />
            Details
          </Link>
          {application.aiGeneratedDetails && (
            <button
              onClick={() => onViewDetails(application)}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-gray-100 border border-gray-200 rounded-full text-xs font-medium text-gray-700 transition-all hover:brightness-110 hover:shadow-sm"
            >
              <Zap className="w-3.5 h-3.5" />
              AI Details
            </button>
          )}
          <button
            className="flex items-center gap-1.5 px-3 py-1.5 bg-white border border-gray-200 rounded-full text-xs font-medium text-gray-600 transition-all hover:bg-gray-50 hover:border-gray-300"
          >
            <Building2 className="w-3.5 h-3.5" />
            Company
          </button>
        </div>
      </div>
    </div>
  )
}

// Modal to display AI-generated details
interface AIDetailsModalProps {
  application: CompletedApplicationData
  isOpen: boolean
  onClose: () => void
}

export function AIDetailsModal({ application, isOpen, onClose }: AIDetailsModalProps) {
  if (!isOpen) return null

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[80vh] overflow-hidden animate-in fade-in zoom-in duration-200">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-100">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">{application.title}</h2>
            <p className="text-sm text-gray-500">{application.company}</p>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 rounded-full transition-colors"
          >
            <XCircle className="w-5 h-5 text-gray-500" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto max-h-[calc(80vh-140px)]">
          {application.aiGeneratedDetails?.coverLetter && (
            <div className="mb-6">
              <h3 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <span className="w-2 h-2 bg-[#c5f82a] rounded-full"></span>
                Cover Letter
              </h3>
              <div className="bg-gray-50 rounded-xl p-4 text-sm text-gray-600 whitespace-pre-wrap">
                {application.aiGeneratedDetails.coverLetter}
              </div>
            </div>
          )}

          {application.aiGeneratedDetails?.answers && Object.keys(application.aiGeneratedDetails.answers).length > 0 && (
            <div className="mb-6">
              <h3 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <span className="w-2 h-2 bg-[#c5f82a] rounded-full"></span>
                Application Answers
              </h3>
              <div className="space-y-3">
                {Object.entries(application.aiGeneratedDetails.answers).map(([question, answer]) => (
                  <div key={question} className="bg-gray-50 rounded-xl p-4">
                    <p className="text-xs font-medium text-gray-500 mb-1">{question}</p>
                    <p className="text-sm text-gray-700">{answer}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {application.aiGeneratedDetails?.customizations && application.aiGeneratedDetails.customizations.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                <span className="w-2 h-2 bg-[#c5f82a] rounded-full"></span>
                AI Customizations
              </h3>
              <ul className="space-y-2">
                {application.aiGeneratedDetails.customizations.map((item, index) => (
                  <li key={index} className="flex items-start gap-2 text-sm text-gray-600">
                    <CheckCircle2 className="w-4 h-4 text-green-500 flex-shrink-0 mt-0.5" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-6 border-t border-gray-100">
          <button
            onClick={onClose}
            className="w-full py-2.5 bg-gray-900 text-white rounded-xl font-medium hover:bg-gray-800 transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
