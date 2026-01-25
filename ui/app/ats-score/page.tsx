"use client"

import { Navigation } from "@/components/Navigation"
import { ScanSearch, Upload, CheckCircle } from "lucide-react"

export default function AtsScorePage() {
    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-7xl mx-auto px-4">
                <div className="text-center mb-16 max-w-2xl mx-auto">
                    <div className="inline-flex items-center gap-2 px-4 py-2 bg-indigo-50 text-indigo-600 rounded-full text-sm font-medium mb-4">
                        <ScanSearch className="w-4 h-4" />
                        ATS Checker
                    </div>
                    <h1 className="text-4xl font-bold text-[#0f172a] mb-4">
                        Check Your Resume Score
                    </h1>
                    <p className="text-gray-500 text-lg">
                        Upload your resume to see how well it parses against Applicant Tracking Systems.
                    </p>
                </div>

                {/* Upload Area */}
                <div className="max-w-2xl mx-auto bg-white rounded-3xl border-2 border-dashed border-gray-300 p-12 text-center hover:border-indigo-500 hover:bg-indigo-50/10 transition-colors cursor-pointer group">
                    <div className="w-20 h-20 bg-indigo-50 text-indigo-600 rounded-full flex items-center justify-center mx-auto mb-6 group-hover:scale-110 transition-transform">
                        <Upload className="w-10 h-10" />
                    </div>
                    <h3 className="text-xl font-bold text-gray-900 mb-2">Drop your resume here</h3>
                    <p className="text-gray-500 mb-8">
                        Supports PDF, DOCX (Max 10MB)
                    </p>
                    <button className="px-8 py-3 bg-indigo-600 text-white rounded-xl font-medium hover:bg-indigo-700 transition-colors shadow-lg hover:shadow-indigo-500/25">
                        Select File
                    </button>
                </div>
            </main>
        </div>
    )
}
