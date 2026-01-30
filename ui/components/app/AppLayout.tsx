"use client"

import { AppSidebar } from "./AppSidebar"
import { useState, useEffect, useRef } from "react"
import { Bell, Calendar, Globe, FileText } from "lucide-react"
import { useRouter } from "next/navigation"
import { getApplications } from "@/lib/api"

interface AppLayoutProps {
  children: React.ReactNode
  rightSidebar?: React.ReactNode
}

export function AppLayout({ children, rightSidebar }: AppLayoutProps) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [showNotifications, setShowNotifications] = useState(false)
  const [applicationCount, setApplicationCount] = useState(0)
  const notificationRef = useRef<HTMLDivElement>(null)
  const router = useRouter()

  const today = new Date().toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric"
  })

  // Fetch application count
  useEffect(() => {
    async function fetchCount() {
      try {
        const response = await getApplications(1, 1)
        setApplicationCount(response.total)
      } catch {
        // Ignore errors
      }
    }
    fetchCount()
  }, [])

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (notificationRef.current && !notificationRef.current.contains(event.target as Node)) {
        setShowNotifications(false)
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  return (
    <div className="min-h-screen bg-[#f8f9fa]">
      <AppSidebar
        collapsed={sidebarCollapsed}
        onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      {/* Main Content */}
      <div className={`transition-all duration-300 ${sidebarCollapsed ? "ml-20" : "ml-64"}`}>
        {/* Top Bar */}
        <header className="sticky top-0 z-30 bg-[#f8f9fa] border-b border-gray-200">
          <div className="flex items-center justify-end gap-4 px-6 py-4">
            {/* Notification Bell with Dropdown */}
            <div className="relative" ref={notificationRef}>
              <button
                onClick={() => setShowNotifications(!showNotifications)}
                className="p-2 rounded-full hover:bg-gray-200 transition-colors relative"
              >
                <Bell className="w-5 h-5 text-gray-600" />
                {applicationCount > 0 && (
                  <span className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white text-xs rounded-full flex items-center justify-center">
                    {applicationCount > 9 ? "9+" : applicationCount}
                  </span>
                )}
              </button>

              {/* Dropdown */}
              {showNotifications && (
                <div className="absolute right-0 mt-2 w-72 bg-white rounded-xl shadow-lg border border-gray-200 py-2 z-50">
                  <div className="px-4 py-2 border-b border-gray-100">
                    <h3 className="font-semibold text-gray-900">Applications</h3>
                  </div>
                  <button
                    onClick={() => {
                      router.push("/applications")
                      setShowNotifications(false)
                    }}
                    className="w-full px-4 py-3 flex items-center gap-3 hover:bg-gray-50 transition-colors"
                  >
                    <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                      <FileText className="w-5 h-5 text-blue-600" />
                    </div>
                    <div className="flex-1 text-left">
                      <p className="font-medium text-gray-900">{applicationCount} Jobs Applied</p>
                      <p className="text-sm text-gray-500">View all your applications</p>
                    </div>
                  </button>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2 px-4 py-2 bg-white rounded-full border border-gray-200">
              <Calendar className="w-4 h-4 text-gray-500" />
              <span className="text-sm text-gray-700">{today}</span>
            </div>
            <div className="flex items-center gap-2 px-4 py-2 bg-white rounded-full border border-gray-200 cursor-pointer hover:bg-gray-50">
              <Globe className="w-4 h-4 text-gray-500" />
              <span className="text-sm text-gray-700">English</span>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <div className="flex">
          <main className={`flex-1 p-6 ${rightSidebar ? "pr-0" : ""}`}>
            {children}
          </main>

          {/* Right Sidebar */}
          {rightSidebar && (
            <aside className="w-80 p-6 border-l border-gray-200 bg-white min-h-[calc(100vh-73px)]">
              {rightSidebar}
            </aside>
          )}
        </div>
      </div>
    </div>
  )
}
