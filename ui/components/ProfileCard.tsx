"use client"

import { useState } from "react"
import { Plus } from "lucide-react"
import { CreateProfileModal } from "./CreateProfileModal"

interface ProfileCardProps {
  onProfileCreated?: (profileName: string, creationMethod: "upload" | "scratch") => void
}

export function ProfileCard({ onProfileCreated }: ProfileCardProps) {
  const [isModalOpen, setIsModalOpen] = useState(false)

  return (
    <>
      <div
        onClick={() => setIsModalOpen(true)}
        className="bg-white border border-gray-200 rounded-lg shadow-sm p-12 flex flex-col items-center justify-center aspect-square cursor-pointer hover:shadow-md transition-shadow"
      >
        <div className="w-16 h-16 bg-gray-200 rounded-full flex items-center justify-center mb-5">
          <Plus className="w-6 h-6 text-black" />
        </div>
        <h3 className="text-lg font-bold text-black mb-2">Create New Profile</h3>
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
