"use client"

import { useRouter } from "next/navigation"
import { ProfileCard } from "@/components/ProfileCard"

export default function ProfilePage() {
  const router = useRouter()

  const handleProfileCreated = (profileName: string, creationMethod: "upload" | "scratch") => {
    // Navigate to profile view with query params
    const encodedName = encodeURIComponent(profileName)
    router.push(`/profile/view?name=${encodedName}&method=${creationMethod}`)
  }

  return (
    <div className="min-h-screen bg-white">
      <main className="pt-16 pb-16 max-w-6xl mx-auto">
        <div className="px-8">
          <h1 className="text-4xl font-bold text-black mb-12">Profile Management</h1>
          <h2 className="text-3xl font-bold text-black mb-8">My Profiles</h2>
        </div>
        <div className="px-8 max-w-sm">
          <ProfileCard onProfileCreated={handleProfileCreated} />
        </div>
      </main>
    </div>
  )
}
