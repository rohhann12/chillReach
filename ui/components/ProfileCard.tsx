"use client"

import { useState } from "react"
import { Plus } from "lucide-react"
import { CreateProfileModal } from "./CreateProfileModal"
import { ProfileData } from "@/types/profile"

interface ProfileCardProps {
  onProfileCreated?: (profileName: string, creationMethod: "upload" | "scratch", profileData?: ProfileData) => void
}

export function ProfileCard({ onProfileCreated }: ProfileCardProps) {
  const [isModalOpen, setIsModalOpen] = useState(false)

  return (
    <>
      <div
        onClick={() => setIsModalOpen(true)}
        className="w-72 h-48 bg-white border-2 border-gray-200 rounded-xl p-6 flex flex-col items-center justify-center cursor-pointer hover:border-blue-500 hover:shadow-lg transition-all"
      >
        <div className="w-12 h-12 bg-gray-200 rounded-full flex items-center justify-center mb-4">
          <Plus className="w-6 h-6 text-black" />
        </div>
        <h3 className="text-lg font-bold text-black mb-1">Create New Profile</h3>
        <p className="text-sm text-gray-600 text-center">Upload resume or start from scratch</p>
      </div>
      <CreateProfileModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onProfileCreated={onProfileCreated}
      />
    </>
  )
}
