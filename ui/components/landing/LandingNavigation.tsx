"use client"

import Link from "next/link"
import { useState } from "react"
import { Menu, X } from "lucide-react"

export function LandingNavigation() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <nav className="bg-white border-b border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2">
            <div className="w-8 h-8 bg-[#c5f82a] rounded-lg flex items-center justify-center">
              <span className="text-black font-bold text-sm">CR</span>
            </div>
            <span className="text-xl font-bold text-gray-900">ChillReach</span>
          </Link>

          {/* Desktop Navigation */}
          <div className="hidden md:flex items-center gap-8">
            <Link href="/" className="text-gray-900 font-medium text-sm hover:text-[#c5f82a] transition-colors">
              Home
            </Link>
            <Link href="/jobs" className="text-gray-600 text-sm hover:text-gray-900 transition-colors">
              Find Jobs
            </Link>
            <Link href="/b2b" className="text-gray-600 text-sm hover:text-gray-900 transition-colors">
              For Employers
            </Link>
            <Link href="/candidates" className="text-gray-600 text-sm hover:text-gray-900 transition-colors">
              Find Candidates
            </Link>
            <Link href="/advice" className="text-gray-600 text-sm hover:text-gray-900 transition-colors">
              Career Advice
            </Link>
          </div>

          {/* Auth Buttons */}
          <div className="hidden md:flex items-center gap-3">
            <Link
              href="/login"
              className="px-6 py-2.5 border border-gray-300 text-gray-900 rounded-full font-medium text-sm hover:bg-gray-50 transition-colors"
            >
              Login
            </Link>
            <Link
              href="/signup"
              className="px-6 py-2.5 bg-[#c5f82a] text-black rounded-full font-medium text-sm hover:bg-[#b5e825] transition-colors"
            >
              Register Now
            </Link>
          </div>

          {/* Mobile menu button */}
          <button
            type="button"
            className="md:hidden p-2 rounded-md text-gray-600 hover:text-gray-900"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>

        {/* Mobile Navigation */}
        {mobileMenuOpen && (
          <div className="md:hidden py-4 border-t border-gray-100">
            <div className="flex flex-col gap-4">
              <Link href="/" className="text-gray-900 font-medium text-sm">Home</Link>
              <Link href="/jobs" className="text-gray-600 text-sm">Find Jobs</Link>
              <Link href="/b2b" className="text-gray-600 text-sm">For Employers</Link>
              <Link href="/candidates" className="text-gray-600 text-sm">Find Candidates</Link>
              <Link href="/advice" className="text-gray-600 text-sm">Career Advice</Link>
              <div className="flex flex-col gap-2 pt-2">
                <Link
                  href="/login"
                  className="w-full text-center px-6 py-2.5 border border-gray-300 text-gray-900 rounded-full font-medium text-sm hover:bg-gray-50 transition-colors"
                >
                  Login
                </Link>
                <Link
                  href="/signup"
                  className="w-full text-center px-6 py-2.5 bg-[#c5f82a] text-black rounded-full font-medium text-sm"
                >
                  Register Now
                </Link>
              </div>
            </div>
          </div>
        )}
      </div>
    </nav>
  )
}
