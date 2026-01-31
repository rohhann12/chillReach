"use client"

import { useState, useEffect, useRef } from "react"
import Link from "next/link"
import { ChevronDown, User, LogOut } from "lucide-react"
import { logout as apiLogout } from "@/lib/api"

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null
  const value = `; ${document.cookie}`
  const parts = value.split(`; ${name}=`)
  if (parts.length === 2) return parts.pop()?.split(";").shift() || null
  return null
}

function parseJWT(token: string): any {
  try {
    const base64Url = token.split(".")[1]
    const base64 = base64Url.replace(/-/g, "+").replace(/_/g, "/")
    const jsonPayload = decodeURIComponent(
      atob(base64)
        .split("")
        .map((c) => "%" + ("00" + c.charCodeAt(0).toString(16)).slice(-2))
        .join("")
    )
    return JSON.parse(jsonPayload)
  } catch {
    return null
  }
}

export function UserProfile() {
  const [user, setUser] = useState<{ name?: string; email?: string } | null>(null)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const userMenuRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const token = getCookie("auth_token")
    if (token) {
      const payload = parseJWT(token)
      if (payload) {
        setUser({
          name: payload.name || payload.username,
          email: payload.email
        })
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
    // Clear auth_token cookie
    document.cookie = "auth_token=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;"
    setShowUserMenu(false)
    // Full reload to clear all state and cookies
    window.location.href = "/"
  }

  return (
    <div className="relative" ref={userMenuRef}>
      {/* User Menu Dropdown */}
      {showUserMenu && (
        <div className="absolute right-0 top-full mt-2 w-56 bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden z-50">
          <Link
            href="/profile"
            onClick={() => setShowUserMenu(false)}
            className="flex items-center gap-3 px-4 py-3 hover:bg-gray-50 transition-colors"
          >
            <User className="w-4 h-4 text-gray-500" />
            <span className="text-sm text-gray-700">My Profile</span>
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
        className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-white border border-gray-200 hover:bg-gray-50 transition-colors"
      >
        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center text-white font-medium text-xs">
          {user?.name ? user.name.charAt(0).toUpperCase() : "U"}
        </div>
        <ChevronDown className={`w-3.5 h-3.5 text-gray-400 transition-transform ${showUserMenu ? "rotate-180" : ""}`} />
      </button>
    </div>
  )
}
