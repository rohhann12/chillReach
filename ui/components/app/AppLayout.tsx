"use client"

import { AppSidebar } from "./AppSidebar"
import { useState } from "react"
import { Bell, Calendar, Globe } from "lucide-react"

interface AppLayoutProps {
  children: React.ReactNode
  rightSidebar?: React.ReactNode
}

export function AppLayout({ children, rightSidebar }: AppLayoutProps) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)

  const today = new Date().toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric"
  })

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
            <button className="p-2 rounded-full hover:bg-gray-200 transition-colors">
              <Bell className="w-5 h-5 text-gray-600" />
            </button>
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
