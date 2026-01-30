"use client"

import { Navigation } from "@/components/Navigation"
import { ChevronLeft, Send, Save, PenLine, Mail } from "lucide-react"
import Link from "next/link"
import { useState } from "react"
import { toast } from "sonner"

export default function ComposePage() {
    const [email, setEmail] = useState({
        to: '',
        subject: '',
        body: ''
    })
    const [sending, setSending] = useState(false)
    const [sent, setSent] = useState(false)

    const handleSend = () => {
        if (!email.to || !email.subject || !email.body) {
            toast.error("Missing fields", { description: "Please fill in all fields before sending" })
            return
        }
        setSending(true)
        toast.loading("Sending message...")
        // Simulate sending
        setTimeout(() => {
            setSending(false)
            setSent(true)
            toast.dismiss()
            toast.success("Message sent!", { description: `Email sent to ${email.to}` })
            // Reset after 3 seconds
            setTimeout(() => setSent(false), 3000)
        }, 1500)
    }

    const handleSaveDraft = () => {
        toast.success("Draft saved", { description: "Your message has been saved as a draft" })
    }

    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-4xl mx-auto px-4">
                {/* Header */}
                <div className="mb-8">
                    <Link
                        href="/"
                        className="inline-flex items-center gap-2 text-gray-500 hover:text-gray-700 mb-4 transition-colors"
                    >
                        <ChevronLeft className="w-4 h-4" />
                        Back to Dashboard
                    </Link>
                    <div className="flex items-center gap-4">
                        <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-500 to-cyan-500 flex items-center justify-center">
                            <PenLine className="w-7 h-7 text-white" />
                        </div>
                        <div>
                            <h1 className="text-3xl font-bold text-[#0f172a]">New Message</h1>
                            <p className="text-gray-500 mt-1">
                                Craft your personalized outreach email
                            </p>
                        </div>
                    </div>
                </div>

                {/* Composer */}
                <div className="bg-white rounded-2xl border border-gray-100 shadow-xl overflow-hidden">
                    {/* Toolbar */}
                    <div className="bg-gray-50 border-b border-gray-100 px-6 py-4 flex items-center justify-between">
                        <div className="flex items-center gap-2 text-sm font-medium text-gray-600">
                            <span className="w-2 h-2 rounded-full bg-green-500"></span>
                            Draft saved
                        </div>
                        <div className="flex gap-3">
                            <button
                                onClick={handleSaveDraft}
                                className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-100 transition-colors">
                                <Save className="w-4 h-4" />
                                Save Draft
                            </button>
                        </div>
                    </div>

                    <div className="p-8 space-y-6">
                        {/* To Field */}
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">To</label>
                            <div className="relative">
                                <Mail className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                                <input
                                    type="email"
                                    placeholder="recipient@company.com"
                                    value={email.to}
                                    onChange={(e) => setEmail({ ...email, to: e.target.value })}
                                    className="w-full pl-12 pr-4 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all placeholder:text-gray-400 text-gray-900 bg-white"
                                />
                            </div>
                        </div>

                        {/* Subject Field */}
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">Subject</label>
                            <input
                                type="text"
                                placeholder="Enter email subject..."
                                value={email.subject}
                                onChange={(e) => setEmail({ ...email, subject: e.target.value })}
                                className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all font-medium placeholder:text-gray-400 text-gray-900 bg-white"
                            />
                        </div>

                        {/* Body Field */}
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">Message</label>
                            <textarea
                                placeholder="Write your message here..."
                                value={email.body}
                                onChange={(e) => setEmail({ ...email, body: e.target.value })}
                                rows={12}
                                className="w-full px-4 py-4 bg-gray-50 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all resize-none leading-relaxed placeholder:text-gray-400 text-gray-900 bg-white"
                            />
                        </div>

                        {/* Action Bar */}
                        <div className="pt-6 border-t border-gray-100 flex items-center justify-between">
                            <p className="text-sm text-gray-500">
                                Pro Tip: Keep your message concise and focused on value.
                            </p>
                            <button
                                onClick={handleSend}
                                disabled={sending || sent}
                                className={`flex items-center gap-2 px-8 py-3 rounded-xl font-semibold text-white transition-all shadow-lg hover:shadow-xl ${sent
                                        ? "bg-green-500 hover:bg-green-600"
                                        : "bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)]"
                                    }`}
                            >
                                {sending ? (
                                    <>
                                        <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                        Sending...
                                    </>
                                ) : sent ? (
                                    <>
                                        <div className="w-5 h-5 flex items-center justify-center border-2 border-white rounded-full">
                                            <span className="block w-2.5 h-1.5 border-b-2 border-l-2 border-white -rotate-45 -mt-0.5" />
                                        </div>
                                        Sent!
                                    </>
                                ) : (
                                    <>
                                        Send Message
                                        <Send className="w-4 h-4" />
                                    </>
                                )}
                            </button>
                        </div>
                    </div>
                </div>
            </main>
        </div>
    )
}
