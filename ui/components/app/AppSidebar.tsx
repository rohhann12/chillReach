"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import {
  LayoutDashboard,
  Globe,
  FileText,
  Bookmark,
  PanelLeftClose,
  Mail,
  FileCode,
  Sparkles,
  ChevronDown
} from "lucide-react"
import { useState } from "react"

interface NavItemProps {
  href: string
  icon: React.ReactNode
  label: string
  active?: boolean
  showLabel?: boolean
}

function NavItem({ href, icon, label, active, showLabel = true }: NavItemProps) {
  return (
    <Link
      href={href}
      className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${
        active
          ? "bg-[#c5f82a] text-black font-medium"
          : "text-gray-600 hover:bg-gray-100"
      } ${!showLabel ? "justify-center" : ""}`}
    >
      {icon}
      {showLabel && <span className="text-sm whitespace-nowrap">{label}</span>}
    </Link>
  )
}

interface AppSidebarProps {
  collapsed?: boolean
  onToggle?: () => void
}

export function AppSidebar({ collapsed = false, onToggle }: AppSidebarProps) {
  const pathname = usePathname()
  const [isHovered, setIsHovered] = useState(false)
  const [expandedSections, setExpandedSections] = useState({ jobs: true, email: true })

  // Determine if we should show expanded state (either not collapsed OR hovered while collapsed)
  const showExpanded = !collapsed || isHovered

  const toggleSection = (section: string) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }))
  }

  const jobsItems = [
    { href: "/jobs", icon: <Globe className="w-5 h-5" />, label: "Explore Jobs" },
    { href: "/recommended-jobs", icon: <Sparkles className="w-5 h-5" />, label: "Recommended Jobs" },
    { href: "/applications", icon: <FileText className="w-5 h-5" />, label: "My Applications" },
    { href: "/saved", icon: <Bookmark className="w-5 h-5" />, label: "Saved Jobs" },
  ]

  const emailItems = [
    { href: "/cold-emails", icon: <Mail className="w-5 h-5" />, label: "Cold Emails" },
    { href: "/cold-templates", icon: <FileCode className="w-5 h-5" />, label: "Email Templates" },
  ]

  return (
    <aside
      className={`fixed left-0 top-0 h-screen bg-white border-r border-gray-200 flex flex-col transition-all duration-300 z-40 ${
        showExpanded ? "w-64" : "w-20"
      }`}
      onMouseEnter={() => collapsed && setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Logo */}
      <div className={`p-6 flex items-center ${showExpanded ? "justify-between" : "justify-center"}`}>
        <Link href="/dashboard" className="flex items-center gap-2">
          <div className="w-8 h-8 bg-[#c5f82a] rounded-lg flex items-center justify-center flex-shrink-0">
            <span className="text-black font-bold text-sm">CR</span>
          </div>
          {showExpanded && <span className="text-xl font-bold text-gray-900 whitespace-nowrap">ChillReach</span>}
        </Link>
        {onToggle && showExpanded && (
          <button
            onClick={onToggle}
            className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-500 flex-shrink-0"
          >
            <PanelLeftClose className="w-5 h-5" />
          </button>
        )}
      </div>


      {/* Main Navigation */}
      <nav className="flex-1 px-4 overflow-y-auto">
        <div className="mb-2">
          {showExpanded && <p className="text-xs font-medium text-gray-400 uppercase tracking-wider mb-2 px-4">Main</p>}
          <div className="space-y-1">
            <NavItem
              href="/dashboard"
              icon={<LayoutDashboard className="w-5 h-5" />}
              label="Overview"
              active={pathname === "/dashboard"}
              showLabel={showExpanded}
            />
          </div>
        </div>

        {/* Jobs Section */}
        <div className="mb-2">
          <button
            onClick={() => toggleSection('jobs')}
            className={`w-full flex items-center gap-2 px-4 py-1.5 rounded-xl transition-colors ${
              expandedSections.jobs
                ? "text-gray-900 hover:bg-gray-100"
                : "text-gray-600 hover:bg-gray-100"
            }`}
          >
            <Globe className="w-5 h-5 flex-shrink-0" />
            {showExpanded && (
              <>
                <span className="text-sm font-medium flex-1 text-left">Jobs</span>
                <ChevronDown className={`w-4 h-4 transition-transform ${expandedSections.jobs ? "rotate-0" : "-rotate-90"}`} />
              </>
            )}
          </button>
          {showExpanded && expandedSections.jobs && (
            <div className="space-y-0.5 mt-1 ml-2 border-l border-gray-200">
              {jobsItems.map((item) => (
                <NavItem
                  key={item.href}
                  href={item.href}
                  icon={item.icon}
                  label={item.label}
                  active={pathname === item.href}
                  showLabel={showExpanded}
                />
              ))}
            </div>
          )}
        </div>

        {/* Email Section */}
        <div className="mb-2">
          <button
            onClick={() => toggleSection('email')}
            className={`w-full flex items-center gap-2 px-4 py-1.5 rounded-xl transition-colors ${
              expandedSections.email
                ? "text-gray-900 hover:bg-gray-100"
                : "text-gray-600 hover:bg-gray-100"
            }`}
          >
            <Mail className="w-5 h-5 flex-shrink-0" />
            {showExpanded && (
              <>
                <span className="text-sm font-medium flex-1 text-left">Email</span>
                <ChevronDown className={`w-4 h-4 transition-transform ${expandedSections.email ? "rotate-0" : "-rotate-90"}`} />
              </>
            )}
          </button>
          {showExpanded && expandedSections.email && (
            <div className="space-y-0.5 mt-1 ml-2 border-l border-gray-200">
              {emailItems.map((item) => (
                <NavItem
                  key={item.href}
                  href={item.href}
                  icon={item.icon}
                  label={item.label}
                  active={pathname === item.href}
                  showLabel={showExpanded}
                />
              ))}
            </div>
          )}
        </div>
      </nav>
    </aside>
  )
}
