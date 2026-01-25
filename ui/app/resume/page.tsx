"use client"

import { Navigation } from "@/components/Navigation"
import { FileText, Hammer, Download, Star } from "lucide-react"

export default function ResumePage() {
    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-7xl mx-auto px-4">
                <div className="text-center mb-16 max-w-2xl mx-auto">
                    <div className="inline-flex items-center gap-2 px-4 py-2 bg-green-50 text-green-600 rounded-full text-sm font-medium mb-4">
                        <FileText className="w-4 h-4" />
                        Resume Builder
                    </div>
                    <h1 className="text-4xl font-bold text-[#0f172a] mb-4">
                        Build a Resume That Wins Interviews
                    </h1>
                    <p className="text-gray-500 text-lg">
                        Create professional, ATS-friendly resumes in minutes.
                    </p>
                </div>

                <div className="max-w-md mx-auto bg-white p-8 rounded-3xl border border-gray-200 shadow-xl text-center">
                    <div className="w-20 h-20 bg-green-100 text-green-600 rounded-full flex items-center justify-center mx-auto mb-6">
                        <Hammer className="w-10 h-10" />
                    </div>
                    <h2 className="text-2xl font-bold text-gray-900 mb-4">Under Construction</h2>
                    <p className="text-gray-500 mb-8">
                        We're putting the finishing touches on our Resume Builder. Check back soon!
                    </p>
                    <button className="w-full py-3 bg-gray-900 text-white rounded-xl font-medium hover:bg-gray-800 transition-colors">
                        Notify Me
                    </button>
                </div>
            </main>
        </div>
    )
}
