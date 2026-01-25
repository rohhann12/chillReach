"use client"

import { useState, useEffect, useRef } from "react"
import { X, Upload, FileText } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

interface CreateProfileModalProps {
  isOpen: boolean
  onClose: () => void
  onProfileCreated?: (profileName: string, creationMethod: "upload" | "scratch") => void
}

export function CreateProfileModal({ isOpen, onClose, onProfileCreated }: CreateProfileModalProps) {
  const [profileName, setProfileName] = useState("")
  const [selectedOption, setSelectedOption] = useState<"upload" | "scratch" | null>(null)
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const modalRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!isOpen) {
      setProfileName("")
      setSelectedOption(null)
      setUploadedFile(null)
      return
    }

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose()
      }
    }

    document.addEventListener("keydown", handleEscape)
    document.body.style.overflow = "hidden"

    return () => {
      document.removeEventListener("keydown", handleEscape)
      document.body.style.overflow = "unset"
    }
  }, [isOpen, onClose])

  const handleBackdropClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget) {
      onClose()
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setUploadedFile(file)
      setSelectedOption("upload")
    }
  }

  const handleUploadClick = () => {
    fileInputRef.current?.click()
    setSelectedOption("upload")
  }

  const handleScratchClick = () => {
    setSelectedOption("scratch")
    setUploadedFile(null)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!profileName.trim() || !selectedOption) return

    // Handle form submission
    console.log("Creating profile:", {
      name: profileName,
      option: selectedOption,
      file: uploadedFile?.name,
    })
    
    // Call the callback to show profile view with creation method
    if (onProfileCreated) {
      onProfileCreated(profileName, selectedOption)
    }
    
    onClose()
  }

  if (!isOpen) return null

  return (
    <div
      ref={modalRef}
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50"
      onClick={handleBackdropClick}
    >
      <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 md:p-6 border-b border-gray-200 sticky top-0 bg-white">
          <h2 className="text-xl md:text-2xl font-bold text-black">Create New Profile</h2>
          <button
            onClick={onClose}
            className="text-gray-500 hover:text-gray-700 transition-colors p-1"
            aria-label="Close"
          >
            <X className="w-5 h-5 md:w-6 md:h-6" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-4 md:p-6">
          <div className="mb-6">
            <label htmlFor="profile-name" className="block text-sm font-medium text-gray-700 mb-2">
              Profile Name
            </label>
            <Input
              id="profile-name"
              type="text"
              placeholder="Enter profile name"
              value={profileName}
              onChange={(e) => setProfileName(e.target.value)}
              className="w-full"
              required
            />
          </div>

          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-4">
              Create Profile From
            </label>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.doc,.docx"
              onChange={handleFileChange}
              className="hidden"
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                type="button"
                onClick={handleUploadClick}
                className={`flex flex-col items-center justify-center p-6 border-2 rounded-lg transition-all cursor-pointer ${
                  selectedOption === "upload"
                    ? "border-blue-500 bg-blue-50"
                    : "border-gray-200 hover:border-blue-500 hover:bg-blue-50"
                }`}
              >
                <div className="w-12 h-12 bg-gray-100 rounded-full flex items-center justify-center mb-3">
                  <Upload className="w-6 h-6 text-black" />
                </div>
                <h3 className="font-semibold text-black mb-1">Upload Resume</h3>
                <p className="text-sm text-gray-600 text-center">Import your existing resume</p>
                {uploadedFile && (
                  <p className="text-xs text-blue-600 mt-2 truncate max-w-full px-2">
                    {uploadedFile.name}
                  </p>
                )}
              </button>

              <button
                type="button"
                onClick={handleScratchClick}
                className={`flex flex-col items-center justify-center p-6 border-2 rounded-lg transition-all cursor-pointer ${
                  selectedOption === "scratch"
                    ? "border-blue-500 bg-blue-50"
                    : "border-gray-200 hover:border-blue-500 hover:bg-blue-50"
                }`}
              >
                <div className="w-12 h-12 bg-gray-100 rounded-full flex items-center justify-center mb-3">
                  <FileText className="w-6 h-6 text-black" />
                </div>
                <h3 className="font-semibold text-black mb-1">Start from Scratch</h3>
                <p className="text-sm text-gray-600 text-center">Build your profile manually</p>
              </button>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row justify-end gap-3 pt-4 border-t border-gray-200">
            <Button
              type="button"
              onClick={onClose}
              className="px-6 bg-black text-white hover:bg-black/90 rounded-md w-full sm:w-auto"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={!selectedOption}
              className="px-6 bg-[#0f172a] text-white hover:bg-[#0f172a]/90 disabled:opacity-50 disabled:cursor-not-allowed rounded-md w-full sm:w-auto"
            >
              Create Profile
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}
