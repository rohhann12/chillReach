"use client"

import { Navigation } from "@/components/Navigation"
import { HeroSearch } from "@/components/HeroSearch"
import { DemoVideo } from "@/components/DemoVideo"
import { JobListings } from "@/components/JobListings"
import { MailAwaySection } from "@/components/MailAwaySection"
import { PricingSection } from "@/components/PricingSection"
import { OurOfferings } from "@/components/OurOfferings"
import { Footer } from "@/components/Footer"

export default function Home() {
  return (
    <div className="min-h-screen bg-slate-100">
      <Navigation />
      <main className="pt-32 pb-16 max-w-6xl mx-auto">
        <HeroSearch />
        <DemoVideo />
        <JobListings />
        <MailAwaySection />
        <OurOfferings />
        <PricingSection />
      </main>
      <Footer />
    </div>
  )
}
