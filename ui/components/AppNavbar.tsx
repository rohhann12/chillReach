"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { useEffect, useRef, useState } from "react"
import { logout as apiLogout } from "@/lib/api"
import { UserCircle } from "lucide-react"

export function AppNavbar() {
	const pathname = usePathname()
	const router = useRouter()
	const [showProfileDropdown, setShowProfileDropdown] = useState(false)
	const dropdownRef = useRef<HTMLDivElement | null>(null)

	useEffect(() => {
		if (!showProfileDropdown) return

		const handleClickOutside = (event: MouseEvent) => {
			if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
				setShowProfileDropdown(false)
			}
		}

		document.addEventListener("mousedown", handleClickOutside)
		return () => document.removeEventListener("mousedown", handleClickOutside)
	}, [showProfileDropdown])

	const handleLogout = async () => {
		try {
			await apiLogout()
		} catch (err) {
			// Ignore logout errors; we'll still clear client state
		}

		if (typeof window !== "undefined") {
			window.localStorage.removeItem("user")
		}

		setShowProfileDropdown(false)
		cookieStore.delete('auth_token')
		window.location.reload()
	}

	const navLinkClass = (href: string) => {
		const base = "text-base font-bold transition-colors hover:underline"
		return pathname === href
			? `${base} text-slate-900`
			: `${base} text-slate-600 hover:text-slate-900`
	}

	return (
		<nav className="w-full bg-slate-100">
			<div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-end gap-5">
				<Link href="/dashboard" className={navLinkClass("/dashboard")}>
					Jobs Selection
				</Link>

				<Link href="/resume" className={navLinkClass("/resume")}>
					Resume Fix
				</Link>

				<Link href="/analytics" className={navLinkClass("/analytics")}>
					Analytics
				</Link>

				<div className="relative ml-4" ref={dropdownRef}>
					<button
						type="button"
						onClick={() => setShowProfileDropdown((prev) => !prev)}
						className="p-1.5 rounded-full hover:bg-slate-200 transition-colors"
					>
						<UserCircle size={28} className="text-slate-600 hover:text-slate-900" />
					</button>
					{showProfileDropdown && (
						<div className="absolute top-full right-0 mt-2 w-40 bg-white border border-gray-100 rounded-xl shadow-lg py-1 text-sm z-50">
							<button
								type="button"
								onClick={() => {
									router.push("/profile")
									setShowProfileDropdown(false)
								}}
								className="w-full text-left px-3 py-2 text-gray-700 hover:bg-gray-50 font-medium"
							>
								Profile
							</button>
							<button
								type="button"
								onClick={handleLogout}
								className="w-full text-left px-3 py-2 text-gray-700 hover:bg-gray-50 font-medium"
							>
								Logout
							</button>
						</div>
					)}
				</div>
			</div>
		</nav>
	)
}
