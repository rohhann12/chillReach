"use client"

import { LandingNavigation } from "@/components/landing/LandingNavigation"
import { HeroSection } from "@/components/landing/HeroSection"
import { TrendingJobs } from "@/components/landing/TrendingJobs"
import { PlatformSolutions } from "@/components/landing/PlatformSolutions"
import { FeaturedJobs } from "@/components/landing/FeaturedJobs"
import { Testimonials } from "@/components/landing/Testimonials"
import { CVSubmission } from "@/components/landing/CVSubmission"
import { Newsletter } from "@/components/landing/Newsletter"
import { LandingFooter } from "@/components/landing/LandingFooter"

export default function Home() {
  return (
    <div className="min-h-screen bg-[#f8f9fa]">
      <LandingNavigation />
      <main>
        <HeroSection />
        <TrendingJobs />
        <PlatformSolutions />
        <FeaturedJobs />
        <Testimonials />
        <CVSubmission />
        <Newsletter />
      </main>
      <LandingFooter />
    </div>
  )
}
