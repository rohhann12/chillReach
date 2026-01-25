"use client"

import { Navigation } from "@/components/Navigation"
import { FileText, Copy, Check, ChevronLeft, Mail } from "lucide-react"
import { useState } from "react"
import Link from "next/link"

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
    },
    {
        id: "cold-outreach",
        title: "Cold Outreach",
        category: "Networking",
        subject: "Impressed by Your Work at [Company]",
        preview: "I recently came across your work on [Project] and was truly impressed...",
        body: `Hi [Name],

I recently came across your work on [Project/Article] and was truly impressed by [Specific Detail].

I'm [Your Name], a [Your Title] passionate about [Field]. I'm currently exploring opportunities in [Industry] and would love to connect with professionals like yourself.

Would you be open to a quick virtual coffee chat? I'd love to hear about your journey and any insights you might have for someone looking to grow in this space.

No pressure at all if you're too busy – I completely understand!

Best,
[Your Name]`
    },
    {
        id: "recruiter-response",
        title: "Recruiter Response",
        category: "Job Search",
        subject: "Re: [Position] Opportunity",
        preview: "Thank you for reaching out about the [Position] role...",
        body: `Hi [Recruiter Name],

Thank you for reaching out about the [Position] opportunity at [Company]. I'm very interested in learning more.

A bit about me: I have [X years] of experience in [Field], with expertise in [Key Skills]. In my current/previous role at [Company], I [Key Achievement].

I'm particularly excited about this opportunity because [Reason]. I'd love to schedule a call to discuss how my background aligns with what you're looking for.

I'm available [Days/Times] for a conversation. Please let me know what works best for you.

Best regards,
[Your Name]`
    }
]

function TemplateCard({ template }: { template: EmailTemplate }) {
    const [copied, setCopied] = useState(false)
    const [expanded, setExpanded] = useState(false)

    const handleCopy = async () => {
        await navigator.clipboard.writeText(template.body)
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
    }

    const categoryColors: Record<string, string> = {
        "Networking": "bg-purple-100 text-purple-700",
        "Job Search": "bg-blue-100 text-blue-700"
    }

    return (
        <div className="bg-white rounded-xl border border-gray-100 p-6 hover:shadow-lg hover:border-blue-200 transition-all duration-300">
            <div className="flex items-start justify-between gap-3 mb-4">
                <div>
                    <div className="flex items-center gap-2 mb-2">
                        <h3 className="font-semibold text-gray-900 text-lg">{template.title}</h3>
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${categoryColors[template.category] || "bg-gray-100 text-gray-700"}`}>
                            {template.category}
                        </span>
                    </div>
                    <div className="text-sm text-gray-500 font-mono bg-gray-50 px-3 py-2 rounded-lg">
                        Subject: {template.subject}
                    </div>
                </div>
            </div>

            {/* Template Preview/Full */}
            <div className={`mt-4 text-sm text-gray-600 whitespace-pre-wrap bg-gray-50 rounded-lg p-4 ${expanded ? '' : 'line-clamp-4'}`}>
                {template.body}
            </div>

            <div className="flex gap-2 mt-4 pt-4 border-t border-gray-100">
                <button
                    onClick={() => setExpanded(!expanded)}
                    className="flex-1 flex items-center justify-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg py-2.5 text-sm font-medium transition-colors"
                >
                    {expanded ? 'Show Less' : 'View Full Template'}
                </button>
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
            </div>
        </div>
    )
}

export default function TemplatesPage() {
    const [filter, setFilter] = useState<string>('all')

    const filteredTemplates = filter === 'all'
        ? EMAIL_TEMPLATES
        : EMAIL_TEMPLATES.filter(t => t.category === filter)

    return (
        <div className="min-h-screen bg-slate-100">
            <Navigation />
            <main className="pt-32 pb-16 max-w-6xl mx-auto px-4">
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
                        <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                            <FileText className="w-7 h-7 text-white" />
                        </div>
                        <div>
                            <h1 className="text-3xl font-bold text-[#0f172a]">Email Templates</h1>
                            <p className="text-gray-500 mt-1">
                                Professional templates for networking and job searching
                            </p>
                        </div>
                    </div>
                </div>

                {/* Filters */}
                <div className="flex gap-2 mb-8">
                    <button
                        onClick={() => setFilter('all')}
                        className={`px-4 py-2 rounded-lg font-medium transition-all ${filter === 'all'
                                ? 'bg-[oklch(20.8%_0.042_265.755)] text-white'
                                : 'bg-white text-gray-600 hover:bg-gray-50 border border-gray-200'
                            }`}
                    >
                        All Templates
                    </button>
                    <button
                        onClick={() => setFilter('Networking')}
                        className={`px-4 py-2 rounded-lg font-medium transition-all ${filter === 'Networking'
                                ? 'bg-purple-600 text-white'
                                : 'bg-white text-gray-600 hover:bg-gray-50 border border-gray-200'
                            }`}
                    >
                        Networking
                    </button>
                    <button
                        onClick={() => setFilter('Job Search')}
                        className={`px-4 py-2 rounded-lg font-medium transition-all ${filter === 'Job Search'
                                ? 'bg-blue-600 text-white'
                                : 'bg-white text-gray-600 hover:bg-gray-50 border border-gray-200'
                            }`}
                    >
                        Job Search
                    </button>
                </div>

                {/* Templates Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {filteredTemplates.map((template) => (
                        <TemplateCard key={template.id} template={template} />
                    ))}
                </div>

                {/* Bottom CTA */}
                <div className="mt-12 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-2xl p-8 border border-blue-100 text-center">
                    <Mail className="w-12 h-12 text-blue-500 mx-auto mb-4" />
                    <h3 className="text-xl font-bold text-gray-900 mb-2">Need a Custom Template?</h3>
                    <p className="text-gray-600 mb-6 max-w-lg mx-auto">
                        Write your own personalized email from scratch with our easy-to-use composer.
                    </p>
                    <Link
                        href="/compose"
                        className="inline-flex items-center gap-2 bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)] text-white px-6 py-3 rounded-xl font-semibold transition-all hover:shadow-lg"
                    >
                        Write Your Own
                    </Link>
                </div>
            </main>
        </div>
    )
}
