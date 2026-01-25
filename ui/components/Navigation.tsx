"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { User } from "lucide-react"
import { useSession, signOut } from "next-auth/react"
import { useState, useEffect, useRef } from "react"

export function Navigation() {
  const pathname = usePathname()
  const { data: session } = useSession()
  const router = useRouter()
  const [showProfileDropdown, setShowProfileDropdown] = useState(false)
  const dropdownRef = useRef<HTMLDivElement>(null)

  const handleSignOut = async () => {
    await signOut({ redirect: false })
    router.push("/")
    setShowProfileDropdown(false)
  }

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setShowProfileDropdown(false)
      }
    }

    if (showProfileDropdown) {
      document.addEventListener("mousedown", handleClickOutside)
    }

    return () => {
      document.removeEventListener("mousedown", handleClickOutside)
    }
  }, [showProfileDropdown])

  return (
    <nav className="fixed top-6 left-0 right-0 z-50 flex justify-center pointer-events-none px-4">
      <div className="pointer-events-auto w-full max-w-5xl bg-white/80 backdrop-blur-md rounded-full shadow-lg border border-white/20 px-6 py-3 flex items-center justify-between transition-all hover:bg-white/90">
        <div className="flex items-center gap-2 select-none">
          <Link href="/" className="text-xl font-bold tracking-tight text-slate-900 flex items-center gap-1">
            <span className="text-blue-600">Get</span>YouJob
          </Link>
        </div>

        <div className="hidden md:flex items-center gap-8">
          {session ? (
            <>
              <Link
                href="/"
                className={pathname === "/" ? "text-slate-900 font-medium" : "text-slate-500 hover:text-slate-900 transition-colors"}
              >
                Home
              </Link>
              <Link
                href="/jobs"
                className={pathname === "/jobs" ? "text-slate-900 font-medium" : "text-slate-500 hover:text-slate-900 transition-colors"}
              >
                Jobs
              </Link>
              <Link
                href="/analytics"
                className={pathname === "/analytics" ? "text-slate-900 font-medium" : "text-slate-500 hover:text-slate-900 transition-colors"}
              >
                Analytics
              </Link>
              <Link
                href="/mail"
                className={pathname === "/mail" ? "text-slate-900 font-medium" : "text-slate-500 hover:text-slate-900 transition-colors"}
              >
                Cold Email
              </Link>
              <Link
                href="/resume"
                className={pathname === "/resume" ? "text-slate-900 font-medium" : "text-slate-500 hover:text-slate-900 transition-colors"}
              >
                Resume
              </Link>
            </>
          ) : (
            <div className="flex items-center gap-6 text-sm font-medium text-slate-600">
              <Link href="/about" className="hover:text-slate-900 transition-colors">About</Link>
              <Link href="/features" className="hover:text-slate-900 transition-colors">Features</Link>
              <Link href="/pricing" className="hover:text-slate-900 transition-colors">Pricing</Link>
            </div>
          )}
        </div>

        <div className="flex items-center gap-4">
          {session ? (
            <>
              {/* Profile Icon Dropdown */}
              <div className="relative" ref={dropdownRef}>
                <button
                  onClick={() => setShowProfileDropdown(!showProfileDropdown)}
                  className="w-10 h-10 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-700 flex items-center justify-center transition-colors font-medium border border-slate-200"
                >
                  {session.user?.name ? (
                    (() => {
                      const names = session.user.name.split(' ')
                      const initials = names.length >= 2
                        ? `${names[0][0]}${names[names.length - 1][0]}`
                        : names[0][0] || ''
                      return initials.toUpperCase()
                    })()
                  ) : (
                    <User className="w-5 h-5" />
                  )}
                </button>
                {showProfileDropdown && (
                  <div className="absolute top-full right-0 mt-2 w-48 bg-white rounded-xl shadow-xl border border-gray-100 py-2 z-50">
                    <Link
                      href="/upgrade"
                      className="block px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50 hover:text-blue-600 font-medium transition-colors"
                      onClick={() => setShowProfileDropdown(false)}
                    >
                      Upgrade
                    </Link>
                    <div className="h-px bg-gray-100 my-1" />
                    <button
                      onClick={handleSignOut}
                      className="w-full text-left block px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50 hover:text-blue-600 font-medium transition-colors"
                    >
                      Log Out
                    </button>
                  </div>
                )}
              </div>
            </>
          ) : (
            <>
              <Link
                href="/login"
                className="text-slate-600 hover:text-slate-900 font-medium text-sm px-2 transition-colors"
              >
                Login
              </Link>
              <Link
                href="/signup"
                className="px-5 py-2.5 bg-[#0f172a] text-white rounded-full hover:bg-[#0f172a]/90 transition-all font-medium text-sm shadow-md shadow-blue-900/10"
              >
                Start selling
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  )
}

