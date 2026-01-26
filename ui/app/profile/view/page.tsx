"use client"

import { useEffect, useState, Suspense } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { AppNavbar } from "@/components/AppNavbar"
import { ProfileView } from "@/components/ProfileView"
import { ProfileData, getEmptyProfile } from "@/types/profile"

function ProfileViewContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [profileData, setProfileData] = useState<ProfileData | null>(null)

  useEffect(() => {
    // Get profile data from URL params or localStorage
    const profileName = searchParams.get("name")
    const creationMethod = searchParams.get("method") as "upload" | "scratch" | null

    // First, try to load from localStorage (this will have parsed resume data)
    const stored = localStorage.getItem("currentProfile")

    if (stored) {
      try {
        const parsedData = JSON.parse(stored) as ProfileData

        // If we have query params, verify this is the right profile
        if (profileName) {
          const decodedName = decodeURIComponent(profileName)

          // Check if the stored profile matches the requested name
          if (parsedData.name === decodedName) {
            // Use the stored (possibly parsed) profile
            setProfileData(parsedData)
            return
          }
        }

        // If no name specified or name matches, use stored profile
        setProfileData(parsedData)
        return
      } catch {
        // Invalid JSON, continue to create new profile
        console.error("Failed to parse stored profile")
      }
    }

    // If no stored profile and we have query params, create new profile
    if (profileName && creationMethod) {
      const decodedName = decodeURIComponent(profileName)
      // Only use empty profile for scratch mode (upload mode should have data in localStorage already)
      const data = getEmptyProfile(decodedName)
      data.creationMethod = creationMethod
      setProfileData(data)
      localStorage.setItem("currentProfile", JSON.stringify(data))
    } else {
      // No profile found, redirect to profile management
      router.push("/profile")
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
      <AppNavbar />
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
