"use client"

import { Check, AlertCircle, Edit, ChevronUp, ChevronDown, Plus } from "lucide-react"

interface ProfileSectionProps {
  title: string
  subtitle?: string
  status?: "success" | "warning" | "info" | "none"
  isExpanded: boolean
  onToggle: () => void
  showEdit: boolean
  onEdit?: () => void
  showAdd?: boolean
  onAdd?: () => void
  children: React.ReactNode
}

export function ProfileSection({
  title,
  subtitle,
  status = "none",
  isExpanded,
  onToggle,
  showEdit,
  onEdit,
  showAdd = false,
  onAdd,
  children,
}: ProfileSectionProps) {
  const StatusIcon = () => {
    if (status === "success") {
      return <Check className="w-5 h-5 text-green-600" />
    }
    if (status === "warning") {
      return <AlertCircle className="w-5 h-5 text-red-600" />
    }
    return null
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 mb-4">
      <div className="flex items-center justify-between p-4 md:p-6 border-b border-gray-200">
        <div className="flex items-center gap-2 flex-1">
          <h3 className="text-lg md:text-xl font-bold text-black">{title}</h3>
          {subtitle && (
            <span className="text-sm md:text-base text-gray-600 font-normal">{subtitle}</span>
          )}
          {status !== "none" && <StatusIcon />}
        </div>
        <div className="flex items-center gap-3">
          {showAdd && (
            <button
              onClick={onAdd}
              className="w-8 h-8 bg-gray-200 rounded-full flex items-center justify-center hover:bg-gray-300 transition-colors"
            >
              <Plus className="w-4 h-4 text-black" />
            </button>
          )}
          {showEdit && (
            <button
              onClick={onEdit}
              className="text-gray-500 hover:text-gray-700 transition-colors"
            >
              <Edit className="w-5 h-5" />
            </button>
          )}
          <button
            onClick={onToggle}
            className="text-gray-500 hover:text-gray-700 transition-colors"
          >
            {isExpanded ? (
              <ChevronUp className="w-5 h-5" />
            ) : (
              <ChevronDown className="w-5 h-5" />
            )}
          </button>
        </div>
      </div>
      {isExpanded && (
        <div className="p-4 md:p-6">
          {children}
        </div>
      )}
    </div>
  )
}
