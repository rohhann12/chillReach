"use client"

import Link from "next/link"
import { Facebook, Instagram, Linkedin, Twitter } from "lucide-react"

export function LandingFooter() {
  return (
    <footer className="bg-white py-16 border-t border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-6 gap-8">
          {/* Logo and description */}
          <div className="lg:col-span-1">
            <Link href="/" className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 bg-[#c5f82a] rounded-lg flex items-center justify-center">
                <span className="text-black font-bold text-sm">CR</span>
              </div>
              <span className="text-xl font-bold text-gray-900">ChillReach</span>
            </Link>
          </div>

          {/* About column */}
          <div>
            <h3 className="font-semibold text-gray-900 mb-4">About</h3>
            <ul className="space-y-3">
              <li>
                <Link href="/press" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Press
                </Link>
              </li>
              <li>
                <Link href="/partners" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Partners Relations
                </Link>
              </li>
              <li>
                <Link href="/blog" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Blog
                </Link>
              </li>
            </ul>
          </div>

          {/* Jobs column */}
          <div>
            <h3 className="font-semibold text-gray-900 mb-4">Jobs</h3>
            <ul className="space-y-3">
              <li>
                <Link href="/referrals" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Job Referrals
                </Link>
              </li>
              <li>
                <Link href="/contact" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Contact Us
                </Link>
              </li>
              <li>
                <Link href="/help" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Help
                </Link>
              </li>
            </ul>
          </div>

          {/* Careers column */}
          <div>
            <h3 className="font-semibold text-gray-900 mb-4">Careers</h3>
            <ul className="space-y-3">
              <li>
                <Link href="/blog" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Blog
                </Link>
              </li>
              <li>
                <Link href="/support" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Help & Support
                </Link>
              </li>
              <li>
                <Link href="/affiliate" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Affiliate
                </Link>
              </li>
            </ul>
          </div>

          {/* Terms column */}
          <div>
            <h3 className="font-semibold text-gray-900 mb-4">Terms</h3>
            <ul className="space-y-3">
              <li>
                <Link href="/privacy" className="text-sm text-gray-500 hover:text-gray-900 transition-colors">
                  Privacy Policy
                </Link>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom bar */}
        <div className="mt-12 pt-8 border-t border-gray-100 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <Link href="#" className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center hover:bg-gray-200 transition-colors">
              <Facebook className="w-4 h-4 text-gray-600" />
            </Link>
            <Link href="#" className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center hover:bg-gray-200 transition-colors">
              <Instagram className="w-4 h-4 text-gray-600" />
            </Link>
            <Link href="#" className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center hover:bg-gray-200 transition-colors">
              <Linkedin className="w-4 h-4 text-gray-600" />
            </Link>
            <Link href="#" className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center hover:bg-gray-200 transition-colors">
              <Twitter className="w-4 h-4 text-gray-600" />
            </Link>
          </div>

          <div className="flex items-center gap-6 text-sm text-gray-500">
            <Link href="/terms" className="hover:text-gray-900 transition-colors">
              Terms & Condition
            </Link>
            <Link href="/privacy" className="hover:text-gray-900 transition-colors">
              Privacy Policy
            </Link>
            <Link href="/support" className="hover:text-gray-900 transition-colors">
              Support
            </Link>
          </div>

          <p className="text-sm text-gray-500">
            &copy;Copyright ChillReach. All Rights Reserved
          </p>
        </div>
      </div>
    </footer>
  )
}
