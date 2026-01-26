"use client"

import { Search, MapPin } from "lucide-react"

export function HeroSection() {
  return (
    <section className="bg-white pt-16 pb-20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 mb-6">
            <div className="w-16 h-16 rounded-full border-2 border-dashed border-[#c5f82a] flex items-center justify-center relative">
              <div className="text-xs text-gray-600 text-center leading-tight">
                <span className="block">Apply for</span>
                <span className="block">a job</span>
              </div>
              <div className="absolute -right-1 -top-1 w-4 h-4 bg-[#c5f82a] rounded-full" />
            </div>
          </div>

          {/* Heading */}
          <h1 className="text-4xl md:text-5xl lg:text-6xl font-bold text-gray-900 mb-4">
            Get The Right Job
            <br />
            You Deserve
          </h1>

          {/* Subheading */}
          <p className="text-gray-500 text-lg mb-10">
            1,80,570 jobs listed here! Your dream jobs is waiting.
          </p>

          {/* Search Bar */}
          <div className="max-w-3xl mx-auto">
            <div className="flex flex-col md:flex-row gap-4 md:gap-0 bg-white rounded-full md:rounded-full shadow-lg border border-gray-200 p-2 md:p-2">
              <div className="flex-1 flex items-center gap-3 px-4 py-2 md:border-r border-gray-200">
                <Search className="w-5 h-5 text-gray-400" />
                <input
                  type="text"
                  placeholder="Job title or keyword"
                  className="w-full outline-none text-gray-700 placeholder-gray-400"
                />
              </div>
              <div className="flex-1 flex items-center gap-3 px-4 py-2">
                <MapPin className="w-5 h-5 text-gray-400" />
                <input
                  type="text"
                  placeholder="New York, USA"
                  className="w-full outline-none text-gray-700 placeholder-gray-400"
                />
              </div>
              <button
                type="button"
                className="px-8 py-3 bg-[#c5f82a] text-black rounded-full font-medium hover:bg-[#b5e825] transition-colors"
              >
                Search
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
