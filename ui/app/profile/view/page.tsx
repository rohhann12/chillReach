"use client"

import { useEffect, useState, Suspense } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { Navigation } from "@/components/Navigation"
import { ProfileView } from "@/components/ProfileView"
import { ProfileData, getEmptyProfile, getSampleProfile } from "@/types/profile"

function ProfileViewContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [profileData, setProfileData] = useState<ProfileData | null>(null)

  useEffect(() => {
    // Get profile data from URL params or localStorage
    const profileName = searchParams.get("name")
    const creationMethod = searchParams.get("method") as "upload" | "scratch" | null

    if (profileName && creationMethod) {
      // Create profile based on method
      const decodedName = decodeURIComponent(profileName)
      const data = creationMethod === "upload"
        ? getSampleProfile(decodedName)
        : getEmptyProfile(decodedName)
      setProfileData(data)
      // Store in localStorage for persistence
      localStorage.setItem("currentProfile", JSON.stringify(data))
    } else {
      // Try to load from localStorage
      const stored = localStorage.getItem("currentProfile")
      if (stored) {
        try {
          setProfileData(JSON.parse(stored))
        } catch (e) {
          // If no valid stored profile, redirect to profile management
          router.push("/profile")
        }
      } else {
        // No profile found, redirect to profile management
        router.push("/profile")
      }
    }
  }, [searchParams, router])

  const handleBackToProfiles = () => {
    router.push("/profile")
  }

  if (!profileData) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-gray-600">Loading profile...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-100">
      <Navigation />
      <ProfileView profileData={profileData} onBack={handleBackToProfiles} />
    </div>
  )
}

export default function ProfileViewPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-gray-600">Loading...</div>
      </div>
    }>
      <ProfileViewContent />
    </Suspense>
  )
}
