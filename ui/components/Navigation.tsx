"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { useEffect, useRef, useState } from "react"
import { logout as apiLogout } from "@/lib/api"

export function Navigation() {
	const pathname = usePathname()
	const router = useRouter()
	const [showProfileDropdown, setShowProfileDropdown] = useState(false)
	const dropdownRef = useRef<HTMLDivElement | null>(null)

	const appRoutes = ["/dashboard", "/jobs", "/profile", "/resume", "/analytics"]
	const isAppRoute = appRoutes.includes(pathname)
	const isLanding = pathname === "/"

	const navLinkClass = (href: string) =>
		pathname === href
			? "text-slate-900 font-medium"
			: "text-slate-500 hover:text-slate-900 transition-colors"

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
		window.location.href = "/"
	}

	return (
		<nav className="fixed top-6 left-0 right-0 z-50 flex justify-center pointer-events-none px-4">
			<div className="pointer-events-auto w-full max-w-5xl bg-white/80 backdrop-blur-md rounded-full shadow-lg border border-white/20 px-6 py-3 flex items-center justify-between transition-all hover:bg-white/90">
				{/* Logo */}
				<div className="flex items-center gap-2 select-none">
					<Link
						href="/"
						className="text-xl font-bold tracking-tight text-slate-900 flex items-center gap-1"
					>
						<span className="text-blue-600">Get</span>YouJob
					</Link>
				</div>

				{/* Center navigation */}
				<div className="hidden md:flex items-center gap-8">
					{isAppRoute ? (
						<>
							<Link href="/dashboard" className={navLinkClass("/dashboard")}>
								Jobs Selection
							</Link>
							<div className="relative" ref={dropdownRef}>
								<button
									type="button"
									onClick={() => setShowProfileDropdown((prev) => !prev)}
									className={navLinkClass("/profile")}
								>
									Profile
								</button>
								{showProfileDropdown && (
									<div className="absolute top-full right-0 mt-2 w-40 bg-white border border-gray-100 rounded-xl shadow-lg py-1 text-sm">
										<button
											type="button"
											onClick={() => {
												router.push("/profile")
												setShowProfileDropdown(false)
											}}
											className="w-full text-left px-3 py-2 text-gray-700 hover:bg-gray-50"
										>
											Profile
											</button>
											<button
												type="button"
												onClick={handleLogout}
												className="w-full text-left px-3 py-2 text-gray-700 hover:bg-gray-50"
											>
												Logout
											</button>
										</div>
									)}
							</div>
							<Link href="/resume" className={navLinkClass("/resume")}>
								Resume Fix
							</Link>
							<Link href="/analytics" className={navLinkClass("/analytics")}>
								Analytics
							</Link>
						</>
					) : isLanding ? (
						<div className="flex items-center gap-6 text-sm font-medium text-slate-600">
							<Link href="/about" className="hover:text-slate-900 transition-colors">
								About
							</Link>
							<Link href="/features" className="hover:text-slate-900 transition-colors">
								Features
							</Link>
							<Link href="/pricing" className="hover:text-slate-900 transition-colors">
								Pricing
							</Link>
						</div>
					) : null}
				</div>

				{/* Right side actions */}
				<div className="flex items-center gap-4">
					{!isAppRoute && (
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
								Get started
							</Link>
						</>
					)}
				</div>
			</div>
		</nav>
	)
}

