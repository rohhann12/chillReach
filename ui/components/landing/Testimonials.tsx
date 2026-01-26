"use client"

import { ChevronLeft, ChevronRight } from "lucide-react"
import { useState } from "react"

interface TestimonialCardProps {
  company: string
  companyLogo: string
  logoColor: string
  quote: string
  author: string
  role: string
}

function TestimonialCard({ company, companyLogo, logoColor, quote, author, role }: TestimonialCardProps) {
  return (
    <div className="bg-white rounded-2xl p-6 border border-gray-100">
      <div className="flex items-center gap-3 mb-4">
        <div className={`w-10 h-10 rounded-lg ${logoColor} flex items-center justify-center text-white font-bold text-sm`}>
          {companyLogo}
        </div>
        <span className="font-semibold text-gray-900">{company}</span>
      </div>

      <p className="text-gray-600 text-sm mb-6 leading-relaxed">
        &ldquo;{quote}&rdquo;
      </p>

      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center">
          <span className="text-sm font-medium text-gray-600">
            {author.split(" ").map(n => n[0]).join("")}
          </span>
        </div>
        <div>
          <p className="font-medium text-gray-900 text-sm">{author}</p>
          <p className="text-xs text-gray-500">{role}</p>
        </div>
      </div>
    </div>
  )
}

export function Testimonials() {
  const testimonials: TestimonialCardProps[] = [
    {
      company: "Mailchimp",
      companyLogo: "MC",
      logoColor: "bg-yellow-400",
      quote: "I can't thank ChillReach enough for connecting me with the perfect software engineering job. The job matching algorithm is spot on, and the job alerts kept me updated on new opportunities. It's a game-changer for anyone in the tech industry.",
      author: "Ibrahim Hamza",
      role: "Product Designer",
    },
    {
      company: "Mailchimp",
      companyLogo: "MC",
      logoColor: "bg-yellow-400",
      quote: "I can't thank ChillReach enough for connecting me with the perfect software engineering job. The job matching algorithm is spot on, and the job alerts kept me updated on new opportunities. It's a game-changer for anyone in the tech industry.",
      author: "Ibrahim Hamza",
      role: "Product Designer",
    },
  ]

  return (
    <section className="bg-white py-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 items-start">
          {/* Left side - Title */}
          <div>
            <h2 className="text-2xl font-bold text-gray-900 mb-4">
              Review of People
              <br />
              Who Have Found
              <br />
              Jobs
            </h2>
            <div className="flex items-center gap-2 mt-6">
              <button
                type="button"
                className="w-10 h-10 rounded-full border border-gray-200 flex items-center justify-center hover:bg-gray-50 transition-colors"
              >
                <ChevronLeft className="w-5 h-5 text-gray-600" />
              </button>
              <button
                type="button"
                className="w-10 h-10 rounded-full border border-gray-200 flex items-center justify-center hover:bg-gray-50 transition-colors"
              >
                <ChevronRight className="w-5 h-5 text-gray-600" />
              </button>
            </div>
          </div>

          {/* Right side - Testimonial cards */}
          <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-6">
            {testimonials.map((testimonial, index) => (
              <TestimonialCard key={index} {...testimonial} />
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
