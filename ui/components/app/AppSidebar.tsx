"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import {
  LayoutDashboard,
  Globe,
  FileText,
  MessageSquare,
  Bookmark,
  FileEdit,
  HelpCircle,
  ChevronUp,
  Search,
  PanelLeftClose,
  LogOut,
  User,
  Settings
} from "lucide-react"
import { useState, useEffect, useRef } from "react"
import { logout as apiLogout } from "@/lib/api"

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
  const router = useRouter()
  const [user, setUser] = useState<{ name?: string; email?: string } | null>(null)
  const [isHovered, setIsHovered] = useState(false)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const userMenuRef = useRef<HTMLDivElement>(null)

  // Determine if we should show expanded state (either not collapsed OR hovered while collapsed)
  const showExpanded = !collapsed || isHovered

  useEffect(() => {
    const stored = localStorage.getItem("user")
    if (stored) {
      try {
        setUser(JSON.parse(stored))
      } catch {
        // ignore
      }
    }
  }, [])

  // Close user menu when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (userMenuRef.current && !userMenuRef.current.contains(event.target as Node)) {
        setShowUserMenu(false)
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  const handleLogout = async () => {
    try {
      await apiLogout()
    } catch {
      // Ignore errors
    }
    localStorage.removeItem("user")
    setShowUserMenu(false)
    window.location.href = "/"
  }

  const mainNavItems = [
    { href: "/dashboard", icon: <LayoutDashboard className="w-5 h-5" />, label: "Overview" },
    { href: "/jobs", icon: <Globe className="w-5 h-5" />, label: "Explore Jobs" },
    { href: "/applications", icon: <FileText className="w-5 h-5" />, label: "My Applications" },
    { href: "/inbox", icon: <MessageSquare className="w-5 h-5" />, label: "Inbox" },
    { href: "/saved", icon: <Bookmark className="w-5 h-5" />, label: "Saved Jobs" },
  ]

  const otherNavItems = [
    { href: "/blog", icon: <FileEdit className="w-5 h-5" />, label: "Blog & Article" },
    { href: "/help", icon: <HelpCircle className="w-5 h-5" />, label: "Help Center" },
  ]

  return (
    <aside
      className={`fixed left-0 top-0 h-screen bg-white border-r border-gray-200 flex flex-col transition-all duration-300 z-40 ${
        showExpanded ? "w-64" : "w-20"
      }`}
      onMouseEnter={() => collapsed && setIsHovered(true)}
      onMouseLeave={() => {
        setIsHovered(false)
        setShowUserMenu(false)
      }}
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

      {/* Search */}
      {showExpanded && (
        <div className="px-4 mb-4">
          <div className="flex items-center gap-2 px-4 py-2.5 bg-gray-100 rounded-xl">
            <Search className="w-4 h-4 text-gray-400 flex-shrink-0" />
            <input
              type="text"
              placeholder="Search Anything..."
              className="bg-transparent outline-none text-sm text-gray-700 placeholder-gray-400 w-full"
            />
          </div>
        </div>
      )}

      {/* Main Navigation */}
      <nav className="flex-1 px-4 overflow-y-auto">
        <div className="mb-6">
          {showExpanded && <p className="text-xs font-medium text-gray-400 uppercase tracking-wider mb-3 px-4">Main</p>}
          <div className="space-y-1">
            {mainNavItems.map((item) => (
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
        </div>

        <div>
          {showExpanded && <p className="text-xs font-medium text-gray-400 uppercase tracking-wider mb-3 px-4">Others</p>}
          <div className="space-y-1">
            {otherNavItems.map((item) => (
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
        </div>
      </nav>

      {/* User Profile with Dropdown */}
      <div className={`p-4 border-t border-gray-100 relative ${!showExpanded ? "flex justify-center" : ""}`} ref={userMenuRef}>
        {/* User Menu Dropdown */}
        {showUserMenu && (
          <div className="absolute bottom-full left-4 right-4 mb-2 bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden z-50">
            <Link
              href="/profile"
              onClick={() => setShowUserMenu(false)}
              className="flex items-center gap-3 px-4 py-3 hover:bg-gray-50 transition-colors"
            >
              <User className="w-4 h-4 text-gray-500" />
              <span className="text-sm text-gray-700">My Profile</span>
            </Link>
            <Link
              href="/settings"
              onClick={() => setShowUserMenu(false)}
              className="flex items-center gap-3 px-4 py-3 hover:bg-gray-50 transition-colors"
            >
              <Settings className="w-4 h-4 text-gray-500" />
              <span className="text-sm text-gray-700">Settings</span>
            </Link>
            <div className="border-t border-gray-100" />
            <button
              onClick={handleLogout}
              className="flex items-center gap-3 px-4 py-3 hover:bg-red-50 transition-colors w-full text-left"
            >
              <LogOut className="w-4 h-4 text-red-500" />
              <span className="text-sm text-red-600">Logout</span>
            </button>
          </div>
        )}

        {/* User Profile Button */}
        <button
          onClick={() => setShowUserMenu(!showUserMenu)}
          className={`flex items-center gap-3 p-3 rounded-xl bg-gray-50 hover:bg-gray-100 transition-colors w-full ${!showExpanded ? "justify-center" : ""}`}
        >
          <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center text-white font-medium flex-shrink-0">
            {user?.name ? user.name.charAt(0).toUpperCase() : "U"}
          </div>
          {showExpanded && (
            <>
              <div className="flex-1 min-w-0 text-left">
                <p className="text-sm font-medium text-gray-900 truncate">
                  {user?.name || "User"}
                </p>
                <p className="text-xs text-gray-500 truncate">
                  @{user?.email?.split("@")[0] || "user"}
                </p>
              </div>
              <ChevronUp className={`w-4 h-4 text-gray-400 transition-transform flex-shrink-0 ${showUserMenu ? "" : "rotate-180"}`} />
            </>
          )}
        </button>
      </div>
    </aside>
  )
}
