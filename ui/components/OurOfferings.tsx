"use client"

import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import Link from "next/link"

/**
 * Offering data structure
 * Each offering has an id, title, description, and icon
 */
const offerings = [
    {
        id: 1,
        title: "Auto-Apply",
        description: "Let our AI automatically apply to jobs that match your profile.",
        icon: "📨",
        href: "/jobs"
    },
    {
        id: 2,
        title: "Cold Email",
        description: "AI-powered cold emails that get responses and land interviews.",
        icon: "📝",
        href: "/mail"
    },
    {
        id: 3,
        title: "Resume Builder",
        description: "Create AI-optimized resumes with the highest ATS score.",
        icon: "📊",
        href: "/resume"
    }
]

/**
 * OurOfferings Component
 * 
 * Features:
 * - Cards displayed in a horizontal flex-row layout
 * - Square cards with equal width and height
 * - Hover effect: A highlight background slides to the currently hovered card
 *   (inspired by Aceternity UI card-hover-effect)
 * - The highlight uses AnimatePresence and layoutId for smooth transitions
 */


export function OurOfferings() {
    // Track which card is currently hovered
    const [hoveredIndex, setHoveredIndex] = useState<number | null>(null)

    return (
        <section className="relative py-24 px-6 bg-gradient-to-b from-slate-100 to-slate-200 min-h-[80vh]">


            {/* Cards Container - Horizontal Row Layout */}
            <div className="max-w-6xl mx-auto">
                <div
                    className="flex flex-row gap-4 justify-center"
                >
                    {offerings.map((offering, index) => (
                        <Link
                            href={offering.href}
                            className="relative group block"
                            onMouseEnter={() => setHoveredIndex(index)}
                            onMouseLeave={() => setHoveredIndex(null)}
                        >
                            {/**
               * Hover Highlight Effect (Aceternity-style)
               * 
               * How it works:
               * - When a card is hovered, we render a motion.span with layoutId="hoverBackground"
               * - AnimatePresence tracks which card has the highlight
               * - layoutId causes Framer Motion to animate the background sliding
               *   from the previous card position to the new one
               * - This creates the smooth "sliding highlight" effect
               */}
                            <AnimatePresence>
                                {hoveredIndex === index && (
                                    <motion.span
                                        className="absolute inset-0 bg-gradient-to-br from-blue-500/20 via-blue-400/25 to-blue-300/20 rounded-2xl"
                                        layoutId="hoverBackground"
                                        initial={{ opacity: 0 }}
                                        animate={{
                                            opacity: 1,
                                            transition: { duration: 0.15 }
                                        }}
                                        exit={{
                                            opacity: 0,
                                            transition: { duration: 0.15, delay: 0.2 }
                                        }}
                                    />
                                )}
                            </AnimatePresence>

                            {/* Card Content - Square Shape */}
                            <div
                                className="relative z-10 w-56 h-56 bg-white rounded-2xl p-6 shadow-lg border border-slate-200 flex flex-col items-center justify-center text-center transition-all duration-300 group-hover:border-blue-300 group-hover:shadow-xl"
                            >
                                {/* Icon */}
                                <div className="w-16 h-16 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center text-3xl shadow-md mb-4">
                                    {offering.icon}
                                </div>

                                {/* Title */}
                                <h3 className="text-lg font-semibold text-slate-900 mb-2 group-hover:text-blue-700 transition-colors duration-300">
                                    {offering.title}
                                </h3>

                                {/* Description */}
                                <p className="text-sm text-slate-600 leading-relaxed">
                                    {offering.description}
                                </p>
                            </div>
                        </Link>
                    ))}
                </div>
            </div>

            {/* Section Header - Moved to bottom left */}
            <div className="absolute bottom-10 left-10 text-left">
                <h2 className="text-4xl font-bold text-slate-900 mb-4">Our offerings</h2>
                <p className="text-lg text-slate-600 max-w-xl">
                    Discover how GetYouJob streamlines your job search with powerful AI-driven tools
                </p>
            </div>
        </section>
    )
}
