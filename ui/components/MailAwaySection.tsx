"use client"

import { Mail, Linkedin, Lock, ExternalLink } from "lucide-react"

interface ContactPerson {
    name: string
    role: string
    company: string
    email: string
    linkedIn?: string
    avatar: string
}

const MOCK_CONTACTS: ContactPerson[] = [
    {
        name: "Sarah Chen",
        role: "CEO",
        company: "Vercel",
        email: "sarah.chen@vercel.com",
        linkedIn: "https://linkedin.com/in/sarahchen",
        avatar: "SC"
    },
    {
        name: "Michael Torres",
        role: "CTO",
        company: "Linear",
        email: "m.torres@linear.app",
        linkedIn: "https://linkedin.com/in/mtorres",
        avatar: "MT"
    },
    {
        name: "Emily Rodriguez",
        role: "VP of Engineering",
        company: "Airbnb",
        email: "emily.r@airbnb.com",
        linkedIn: "https://linkedin.com/in/emilyrodriguez",
        avatar: "ER"
    },
    {
        name: "David Kim",
        role: "Head of Talent",
        company: "Notion",
        email: "david.kim@notion.so",
        linkedIn: "https://linkedin.com/in/davidkim",
        avatar: "DK"
    },
    {
        name: "Lisa Wang",
        role: "Engineering Manager",
        company: "Stripe",
        email: "l.wang@stripe.com",
        linkedIn: "https://linkedin.com/in/lisawang",
        avatar: "LW"
    },
    {
        name: "James Patterson",
        role: "Director of HR",
        company: "Netflix",
        email: "j.patterson@netflix.com",
        linkedIn: "https://linkedin.com/in/jamespatterson",
        avatar: "JP"
    }
]

function ContactCard({ person }: { person: ContactPerson }) {
    const isLocked = true // In real app, this would check user's subscription status

    const roleColors: Record<string, string> = {
        "CEO": "bg-purple-100 text-purple-700",
        "CTO": "bg-blue-100 text-blue-700",
        "VP of Engineering": "bg-green-100 text-green-700",
        "Head of Talent": "bg-orange-100 text-orange-700",
        "Engineering Manager": "bg-cyan-100 text-cyan-700",
        "Director of HR": "bg-pink-100 text-pink-700"
    }

    // Generate blurred email preview (show first few chars + domain hint)
    const getBlurredEmail = (email: string) => {
        const [localPart, domain] = email.split('@')
        return `${localPart.slice(0, 2)}${'•'.repeat(6)}@${domain.slice(0, 2)}${'•'.repeat(4)}`
    }

    return (
        <div className="bg-white rounded-xl border border-gray-100 p-5 hover:shadow-lg hover:border-blue-200 transition-all duration-300 group">
            <div className="flex items-start gap-4">
                {/* Avatar */}
                <div className="w-12 h-12 rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center text-white font-bold text-sm flex-shrink-0">
                    {person.avatar}
                </div>

                {/* Info */}
                <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                        <h3 className="font-semibold text-gray-900">{person.name}</h3>
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${roleColors[person.role] || "bg-gray-100 text-gray-700"}`}>
                            {person.role}
                        </span>
                    </div>
                    <p className="text-sm text-gray-500 mt-0.5">{person.company}</p>

                    {/* Email - Locked/Blurred */}
                    <div className="flex items-center gap-2 mt-3">
                        <div className="flex items-center gap-2 bg-gray-50 rounded-lg px-3 py-2 flex-1 min-w-0 relative overflow-hidden">
                            <Mail className="w-4 h-4 text-gray-400 flex-shrink-0" />
                            {isLocked ? (
                                <>
                                    <span className="text-sm text-gray-400 truncate blur-[3px] select-none">
                                        {getBlurredEmail(person.email)}
                                    </span>
                                    <div className="absolute right-2 top-1/2 -translate-y-1/2">
                                        <Lock className="w-4 h-4 text-gray-400" />
                                    </div>
                                </>
                            ) : (
                                <span className="text-sm text-gray-600 truncate">{person.email}</span>
                            )}
                        </div>
                    </div>
                </div>
            </div>

            {/* Actions */}
            <div className="flex gap-2 mt-4 pt-4 border-t border-gray-100">
                {isLocked ? (
                    <button
                        className="flex-1 flex items-center justify-center gap-2 bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)] text-white rounded-lg py-2.5 text-sm font-medium transition-all shadow-sm hover:shadow-md"
                    >
                        <Lock className="w-4 h-4" />
                        Unlock Email
                    </button>
                ) : (
                    <a
                        href={`mailto:${person.email}?subject=Referral Request - Job Opportunity`}
                        className="flex-1 flex items-center justify-center gap-2 bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)] text-white rounded-lg py-2.5 text-sm font-medium transition-colors"
                    >
                        <Mail className="w-4 h-4" />
                        Send Email
                    </a>
                )}
                {person.linkedIn && (
                    <a
                        href={person.linkedIn}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center justify-center gap-2 bg-blue-100 hover:bg-blue-200 text-blue-700 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors"
                    >
                        <Linkedin className="w-4 h-4" />
                    </a>
                )}
            </div>
        </div>
    )
}

export function MailAwaySection() {
    return (
        <div className="w-full max-w-6xl mx-auto px-4 mt-16 pb-20">
            {/* Header */}
            <div className="flex items-center justify-between mb-8">
                <div>
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center">
                            <Mail className="w-5 h-5 text-white" />
                        </div>
                        <h2 className="text-2xl font-bold text-[#0f172a]">Just a Mail Away</h2>
                    </div>
                    <p className="text-gray-500 mt-2 ml-[52px]">
                        Connect directly with decision makers. Request referrals or reach out for opportunities.
                    </p>
                </div>
                <button className="text-sm text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1">
                    View all contacts
                    <ExternalLink className="w-4 h-4" />
                </button>
            </div>

            {/* Contacts Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {MOCK_CONTACTS.map((person, index) => (
                    <ContactCard key={index} person={person} />
                ))}
            </div>

            {/* Tip Banner */}
            <div className="mt-8 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-2xl p-6 border border-blue-100">
                <div className="flex items-start gap-4">
                    <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                        <span className="text-xl">💡</span>
                    </div>
                    <div>
                        <h3 className="font-semibold text-gray-900">Pro Tip: Personalize Your Outreach</h3>
                        <p className="text-sm text-gray-600 mt-1">
                            Mention a specific project or article they've worked on. Personalized messages have a 3x higher response rate compared to generic templates.
                        </p>
                    </div>
                </div>
            </div>

            {/* Email Composer Buttons */}
            <div className="mt-8 flex flex-col sm:flex-row gap-4">
                <a
                    href="/templates"
                    className="flex-1 flex items-center justify-center gap-3 bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)] text-white rounded-xl py-4 px-6 font-semibold transition-all hover:shadow-lg"
                >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    Choose Mail Template
                </a>
                <a
                    href="/compose"
                    className="flex-1 flex items-center justify-center gap-3 bg-white hover:bg-gray-50 text-[#0f172a] border-2 border-gray-200 hover:border-[oklch(20.8%_0.042_265.755)] rounded-xl py-4 px-6 font-semibold transition-all hover:shadow-lg"
                >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                    </svg>
                    Write Your Own
                </a>
            </div>
        </div>
    )
}
