"use client"

import { Navigation } from "@/components/Navigation"
import { Mail, PenLine, FileText, ArrowRight } from "lucide-react"
import Link from "next/link"

export default function MailPage() {
    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-7xl mx-auto px-4">
                <div className="text-center mb-16 max-w-2xl mx-auto">
                    <div className="inline-flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-600 rounded-full text-sm font-medium mb-4">
                        <Mail className="w-4 h-4" />
                        Email Assistant
                    </div>
                    <h1 className="text-4xl font-bold text-[#0f172a] mb-4">
                        Master Your Cold Outreach
                    </h1>
                    <p className="text-gray-500 text-lg">
                        Use our AI-powered tools to write emails that get replies. Choose a template or draft from scratch.
                    </p>
                </div>

                <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto">
                    {/* Templates Card */}
                    <Link href="/templates" className="group bg-white p-8 rounded-2xl border border-gray-100 shadow-sm hover:shadow-md hover:border-blue-200 transition-all text-center">
                        <div className="w-16 h-16 bg-blue-50 text-blue-600 rounded-2xl flex items-center justify-center mx-auto mb-6 group-hover:scale-110 transition-transform">
                            <FileText className="w-8 h-8" />
                        </div>
                        <h3 className="text-xl font-bold text-gray-900 mb-2">Details Templates</h3>
                        <p className="text-gray-500 mb-6">
                            Browse proven email templates for networking, referrals, and follow-ups.
                        </p>
                        <span className="inline-flex items-center text-blue-600 font-semibold group-hover:gap-2 transition-all">
                            Browse Templates <ArrowRight className="w-4 h-4 ml-1" />
                        </span>
                    </Link>

                    {/* Compose Card */}
                    <Link href="/compose" className="group bg-white p-8 rounded-2xl border border-gray-100 shadow-sm hover:shadow-md hover:border-purple-200 transition-all text-center">
                        <div className="w-16 h-16 bg-purple-50 text-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-6 group-hover:scale-110 transition-transform">
                            <PenLine className="w-8 h-8" />
                        </div>
                        <h3 className="text-xl font-bold text-gray-900 mb-2">Write Custom Email</h3>
                        <p className="text-gray-500 mb-6">
                            Draft and send clear, concise emails with our distraction-free editor.
                        </p>
                        <span className="inline-flex items-center text-purple-600 font-semibold group-hover:gap-2 transition-all">
                            Start Writing <ArrowRight className="w-4 h-4 ml-1" />
                        </span>
                    </Link>
                </div>
            </main>
        </div>
    )
}
