"use client"

import { FileText, PenLine, Copy, Check, ChevronRight } from "lucide-react"
import { useState } from "react"
import { toast } from "sonner"

interface EmailTemplate {
    id: string
    title: string
    category: string
    subject: string
    preview: string
    body: string
}

const EMAIL_TEMPLATES: EmailTemplate[] = [
    {
        id: "referral-request",
        title: "Referral Request",
        category: "Networking",
        subject: "Referral Request for [Position] at [Company]",
        preview: "I came across the [Position] role at [Company] and believe my skills...",
        body: `Hi [Name],

I hope this message finds you well. I came across the [Position] role at [Company] and believe my skills in [Your Skills] would be a great fit.

I noticed you work at [Company] and was wondering if you'd be open to referring me for this position. I have [X years] of experience in [Field] and have worked on [Notable Projects].

I'd be happy to share my resume and discuss further if you're interested.

Thank you for your time!

Best regards,
[Your Name]`
    },
    {
        id: "informational-interview",
        title: "Informational Interview",
        category: "Networking",
        subject: "Quick Question About Your Experience at [Company]",
        preview: "I'm exploring opportunities in [Industry] and would love to learn...",
        body: `Hi [Name],

I'm [Your Name], a [Your Title] with a background in [Your Field]. I'm exploring opportunities in [Industry] and came across your profile.

Your journey at [Company] is inspiring, and I'd love to learn more about your experience there. Would you be open to a brief 15-minute chat?

I'm particularly interested in:
- Your day-to-day responsibilities
- The team culture at [Company]
- Any advice for someone looking to break into [Field]

Thank you for considering my request!

Best,
[Your Name]`
    },
    {
        id: "follow-up",
        title: "Application Follow-up",
        category: "Job Search",
        subject: "Following Up on [Position] Application",
        preview: "I recently applied for the [Position] role and wanted to follow up...",
        body: `Hi [Name],

I hope you're doing well. I recently applied for the [Position] role at [Company] and wanted to follow up on my application.

I'm very excited about this opportunity because [Reason]. My experience in [Relevant Experience] aligns well with what you're looking for.

I'd welcome the chance to discuss how I can contribute to your team. Please let me know if there's any additional information I can provide.

Thank you for your time and consideration.

Best regards,
[Your Name]`
    },
    {
        id: "thank-you",
        title: "Post-Interview Thank You",
        category: "Job Search",
        subject: "Thank You - [Position] Interview",
        preview: "Thank you for taking the time to speak with me about...",
        body: `Hi [Name],

Thank you for taking the time to speak with me about the [Position] role at [Company]. I really enjoyed learning more about the team and the exciting projects you're working on.

Our conversation reinforced my enthusiasm for this opportunity. I was particularly excited to hear about [Specific Topic Discussed].

I believe my experience in [Relevant Skills] would enable me to make meaningful contributions to your team.

Please don't hesitate to reach out if you need any additional information. I look forward to hearing from you.

Best regards,
[Your Name]`
    }
]

function TemplateCard({ template, onCopy }: { template: EmailTemplate; onCopy: (text: string) => void }) {
    const [copied, setCopied] = useState(false)

    const handleCopy = () => {
        onCopy(template.body)
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
    }

    const categoryColors: Record<string, string> = {
        "Networking": "bg-purple-100 text-purple-700",
        "Job Search": "bg-blue-100 text-blue-700"
    }

    return (
        <div className="bg-white rounded-xl border border-gray-100 p-5 hover:shadow-lg hover:border-blue-200 transition-all duration-300">
            <div className="flex items-start justify-between gap-3">
                <div className="flex-1">
                    <div className="flex items-center gap-2 mb-2">
                        <h3 className="font-semibold text-gray-900">{template.title}</h3>
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${categoryColors[template.category] || "bg-gray-100 text-gray-700"}`}>
                            {template.category}
                        </span>
                    </div>
                    <p className="text-sm text-gray-500 mb-3">{template.preview}</p>
                    <div className="text-xs text-gray-400 font-mono bg-gray-50 px-3 py-2 rounded-lg truncate">
                        Subject: {template.subject}
                    </div>
                </div>
            </div>

            <div className="flex gap-2 mt-4 pt-4 border-t border-gray-100">
                <button
                    onClick={handleCopy}
                    className={`flex-1 flex items-center justify-center gap-2 rounded-lg py-2.5 text-sm font-medium transition-all ${copied
                            ? "bg-green-100 text-green-700"
                            : "bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)] text-white"
                        }`}
                >
                    {copied ? (
                        <>
                            <Check className="w-4 h-4" />
                            Copied!
                        </>
                    ) : (
                        <>
                            <Copy className="w-4 h-4" />
                            Copy Template
                        </>
                    )}
                </button>
                <button className="flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors">
                    Preview
                    <ChevronRight className="w-4 h-4" />
                </button>
            </div>
        </div>
    )
}

export function EmailTemplatesSection() {
    const [activeTab, setActiveTab] = useState<'templates' | 'custom'>('templates')
    const [customEmail, setCustomEmail] = useState({
        to: '',
        subject: '',
        body: ''
    })

    const copyToClipboard = async (text: string) => {
        await navigator.clipboard.writeText(text)
        toast.success("Template copied!", { description: "Paste it into your email client" })
    }

    const handleSaveDraft = () => {
        if (!customEmail.body.trim()) {
            toast.error("Empty message", { description: "Please write something before saving" })
            return
        }
        toast.success("Draft saved!", { description: "Your email has been saved" })
    }

    return (
        <div className="w-full max-w-6xl mx-auto px-4 mt-16 pb-20">
            {/* Header */}
            <div className="flex items-center justify-between mb-8">
                <div>
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                            <FileText className="w-5 h-5 text-white" />
                        </div>
                        <h2 className="text-2xl font-bold text-[#0f172a]">Email Composer</h2>
                    </div>
                    <p className="text-gray-500 mt-2 ml-[52px]">
                        Use our templates or craft your own personalized message.
                    </p>
                </div>
            </div>

            {/* Tabs */}
            <div className="flex gap-2 mb-6">
                <button
                    onClick={() => setActiveTab('templates')}
                    className={`flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all ${activeTab === 'templates'
                            ? 'bg-[oklch(20.8%_0.042_265.755)] text-white shadow-lg'
                            : 'bg-white text-gray-600 hover:bg-gray-50 border border-gray-200'
                        }`}
                >
                    <FileText className="w-4 h-4" />
                    Choose Template
                </button>
                <button
                    onClick={() => setActiveTab('custom')}
                    className={`flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all ${activeTab === 'custom'
                            ? 'bg-[oklch(20.8%_0.042_265.755)] text-white shadow-lg'
                            : 'bg-white text-gray-600 hover:bg-gray-50 border border-gray-200'
                        }`}
                >
                    <PenLine className="w-4 h-4" />
                    Write Your Own
                </button>
            </div>

            {/* Content */}
            {activeTab === 'templates' ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {EMAIL_TEMPLATES.map((template) => (
                        <TemplateCard key={template.id} template={template} onCopy={copyToClipboard} />
                    ))}
                </div>
            ) : (
                <div className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
                    <div className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">To</label>
                            <input
                                type="email"
                                placeholder="recipient@company.com"
                                value={customEmail.to}
                                onChange={(e) => setCustomEmail({ ...customEmail, to: e.target.value })}
                                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all placeholder:text-gray-400 text-gray-900 bg-white"
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">Subject</label>
                            <input
                                type="text"
                                placeholder="Enter email subject..."
                                value={customEmail.subject}
                                onChange={(e) => setCustomEmail({ ...customEmail, subject: e.target.value })}
                                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all placeholder:text-gray-400 text-gray-900 bg-white"
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">Message</label>
                            <textarea
                                placeholder="Write your message here..."
                                value={customEmail.body}
                                onChange={(e) => setCustomEmail({ ...customEmail, body: e.target.value })}
                                rows={10}
                                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all resize-none placeholder:text-gray-400 text-gray-900 bg-white"
                            />
                        </div>
                        <div className="flex gap-3 pt-4">
                            <button
                                onClick={handleSaveDraft}
                                className="flex-1 flex items-center justify-center gap-2 bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)] text-white rounded-xl py-3 font-medium transition-all">
                                <PenLine className="w-4 h-4" />
                                Save Draft
                            </button>
                            <button
                                onClick={() => toast("Preview", { description: "Preview feature coming soon!" })}
                                className="flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-xl px-6 py-3 font-medium transition-colors">
                                Preview
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}
