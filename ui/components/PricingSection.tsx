"use client"

import { Check, Zap, Star, Shield } from "lucide-react"

interface PricingPlan {
    name: string
    price: string
    period: string
    description: string
    features: string[]
    highlight?: boolean
    cta: string
    icon: React.ReactNode
}

const PLANS: PricingPlan[] = [
    {
        name: "Starter",
        price: "$0",
        period: "/month",
        description: "Perfect for getting started with your job search.",
        features: [
            "5 AI-tailored applications/week",
            "Basic job matching",
            "Email support",
            "Resume parser"
        ],
        cta: "Get Started",
        icon: <Zap className="w-6 h-6 text-gray-400" />
    },
    {
        name: "Pro",
        price: "$29",
        period: "/month",
        description: "Everything you need to land your dream job faster.",
        features: [
            "Unlimited AI applications",
            "Priority application processing",
            "Advanced portfolio builder",
            "Interview prep assistant",
            "Salary negotiation tools",
            "24/7 Priority support"
        ],
        highlight: true,
        cta: "Upgrade to Pro",
        icon: <Star className="w-6 h-6 text-yellow-500" />
    },
    {
        name: "Enterprise",
        price: "$99",
        period: "/month",
        description: "For power users and career switchers who mean business.",
        features: [
            "Dedicated career coach",
            "Direct referrals to partner companies",
            "Resume rewrite by experts",
            "LinkedIn profile optimization",
            "Mock interviews with seniors",
            "Placement guarantee"
        ],
        cta: "Contact Sales",
        icon: <Shield className="w-6 h-6 text-indigo-500" />
    }
]

export function PricingSection() {
    return (
        <div className="w-full max-w-6xl mx-auto px-4 mt-24 mb-20 md:scroll-mt-32" id="pricing">
            {/* Header */}
            <div className="text-center mb-16 max-w-3xl mx-auto">
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-600 rounded-full text-sm font-medium mb-4">
                    Pricing Plans
                </div>
                <h2 className="text-3xl md:text-4xl font-bold text-[#0f172a] mb-4">
                    Invest in your career
                </h2>
                <p className="text-gray-500 text-lg">
                    Choose the plan that fits your career goals. Cancel or upgrade at any time.
                </p>
            </div>

            {/* Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-8 items-start">
                {PLANS.map((plan, index) => (
                    <div
                        key={index}
                        className={`relative rounded-2xl p-8 transition-all duration-300 ${plan.highlight
                                ? "bg-white border-2 border-[oklch(20.8%_0.042_265.755)] shadow-2xl scale-105 z-10"
                                : "bg-white border border-gray-100 hover:border-blue-200 hover:shadow-xl"
                            }`}
                    >
                        {plan.highlight && (
                            <div className="absolute top-0 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-[oklch(20.8%_0.042_265.755)] text-white px-4 py-1 rounded-full text-sm font-medium whitespace-nowrap shadow-lg">
                                Most Popular
                            </div>
                        )}

                        <div className="flex items-center justify-between mb-6">
                            <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${plan.highlight ? "bg-blue-50" : "bg-gray-50"
                                }`}>
                                {plan.icon}
                            </div>
                            {plan.highlight && (
                                <div className="text-xs font-semibold text-blue-600 bg-blue-50 px-2 py-1 rounded">
                                    RECOMMENDED
                                </div>
                            )}
                        </div>

                        <h3 className="text-xl font-bold text-gray-900 mb-2">{plan.name}</h3>
                        <p className="text-gray-500 text-sm mb-6 h-10">{plan.description}</p>

                        <div className="flex items-baseline gap-1 mb-8">
                            <span className="text-4xl font-bold text-gray-900">{plan.price}</span>
                            <span className="text-gray-500 font-medium">{plan.period}</span>
                        </div>

                        <ul className="space-y-4 mb-8">
                            {plan.features.map((feature, i) => (
                                <li key={i} className="flex items-start gap-3 text-sm text-gray-600">
                                    <Check className={`w-5 h-5 flex-shrink-0 ${plan.highlight ? "text-blue-600" : "text-gray-400"
                                        }`} />
                                    <span>{feature}</span>
                                </li>
                            ))}
                        </ul>

                        <button className={`w-full py-3 rounded-xl font-semibold transition-all ${plan.highlight
                                ? "bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(25%_0.042_265.755)] text-white shadow-lg hover:shadow-xl hover:-translate-y-0.5"
                                : "bg-gray-50 hover:bg-gray-100 text-gray-900 hover:text-blue-600"
                            }`}>
                            {plan.cta}
                        </button>
                    </div>
                ))}
            </div>
        </div>
    )
}
