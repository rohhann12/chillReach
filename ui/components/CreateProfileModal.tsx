"use client"

import { useState, useEffect, useRef } from "react"
import { X, Upload, FileText, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { parseResume, ParsedResumeData } from "@/lib/api"
import { ProfileData, getEmptyProfile } from "@/types/profile"
import { toast } from "sonner"

interface CreateProfileModalProps {
  isOpen: boolean
  onClose: () => void
  onProfileCreated?: (profileName: string, creationMethod: "upload" | "scratch", profileData?: ProfileData) => void
}

/**
 * Convert parsed resume data from the PDF extractor API to our ProfileData format
 */
function convertParsedResumeToProfileData(
  parsedData: ParsedResumeData,
  profileName: string
): ProfileData {
  const profile = getEmptyProfile(profileName)
  profile.creationMethod = "upload"

  if (!parsedData.data) return profile

  const { key_values, sections, raw_text } = parsedData.data

  // Extract from key_values (structured data from PDF)
  for (const kv of key_values) {
    const key = kv.key.toLowerCase()
    const value = kv.value.trim()

    // Personal info
    if (key.includes("name") && !key.includes("company")) {
      const nameParts = value.split(" ")
      if (nameParts.length >= 2) {
        profile.personal.firstName = nameParts[0]
        profile.personal.lastName = nameParts.slice(1).join(" ")
      } else {
        profile.personal.firstName = value
      }
    }
    if (key.includes("email")) profile.personal.email = value
    if (key.includes("phone") || key.includes("mobile")) profile.personal.phone = value
    if (key.includes("city")) profile.personal.city = value
    if (key.includes("state")) profile.personal.state = value
    if (key.includes("country")) profile.personal.country = value
    if (key.includes("address")) profile.personal.address = value
    if (key.includes("linkedin")) profile.jobPreferences.linkedIn = value
    if (key.includes("github")) profile.jobPreferences.github = value
  }

  // Extract from sections
  for (const section of sections) {
    const title = section.title.toLowerCase()
    const content = section.content.trim()

    // Education section
    if (title.includes("education")) {
      // Parse education entries - look for degree patterns
      const lines = content.split("\n").filter(line => line.trim())

      // Try to find institution and degree
      let institution = ""
      let degree = ""
      let duration = ""
      let location = ""

      for (const line of lines) {
        const trimmedLine = line.trim()
        // Check for degree keywords
        if (trimmedLine.match(/bachelor|master|b\.?tech|m\.?tech|b\.?e|m\.?e|b\.?s|m\.?s|phd|diploma/i)) {
          degree = trimmedLine
        }
        // Check for university/college keywords
        else if (trimmedLine.match(/university|college|institute|school/i)) {
          institution = trimmedLine
        }
        // Check for date patterns
        else if (trimmedLine.match(/\d{4}\s*[-–]\s*\d{4}|\d{4}\s*[-–]\s*(present|ongoing|current)/i)) {
          duration = trimmedLine.match(/\d{4}\s*[-–]\s*(\d{4}|present|ongoing|current)/i)?.[0] || ""
        }
        // Check for location (city, state pattern)
        else if (trimmedLine.match(/[A-Z][a-z]+,\s*[A-Z][a-z]+/)) {
          location = trimmedLine
        }
      }

      // If we couldn't parse properly, use first two lines
      if (!institution && lines.length > 0) institution = lines[0]
      if (!degree && lines.length > 1) degree = lines[1]

      if (institution || degree) {
        profile.education.push({
          degree,
          institution,
          location,
          duration,
          gpa: "",
        })
      }
    }

    // Work experience section
    if (title.includes("experience") || title.includes("work")) {
      // Split by job entries - look for role/company patterns
      const content_text = content

      // Try to split by common job title patterns or date patterns
      const jobBlocks = content_text.split(/(?=(?:Software|Senior|Junior|Lead|Principal|Staff|Intern|Developer|Engineer|Manager|Director|Analyst|Designer|Consultant|Associate|Specialist|Coordinator|Executive|Head|VP|CTO|CEO|CFO|COO|Founder|Co-founder)[^\n]*(?:\d{4}|present|ongoing))/i)
        .filter(block => block.trim().length > 20)

      if (jobBlocks.length > 0) {
        for (const block of jobBlocks) {
          const lines = block.split("\n").filter(line => line.trim())
          if (lines.length === 0) continue

          // First line usually has role and date
          const firstLine = lines[0].trim()

          // Extract date from first line
          const dateMatch = firstLine.match(/([A-Z][a-z]{2,8}[\s-]?\d{2,4})\s*[-–]\s*((?:[A-Z][a-z]{2,8}[\s-]?\d{2,4})|present|ongoing|current)/i)
          const duration = dateMatch ? dateMatch[0] : ""

          // Role is the part before the date
          let role = dateMatch ? firstLine.replace(dateMatch[0], "").trim() : firstLine
          role = role.replace(/[-–,]\s*$/, "").trim()

          // Second line usually has company
          const company = lines.length > 1 ? lines[1].trim() : ""

          // Rest is description
          const descriptionLines = lines.slice(2)
          const description = descriptionLines
            .map(l => l.trim())
            .filter(l => l.length > 0)
            .join("\n")

          if (role || company) {
            profile.workExperience.push({
              role,
              company,
              location: "",
              duration,
              description,
            })
          }
        }
      } else {
        // Fallback: treat as single job
        const lines = content.split("\n").filter(line => line.trim())
        if (lines.length > 0) {
          profile.workExperience.push({
            role: lines[0] || "",
            company: lines[1] || "",
            location: "",
            duration: "",
            description: lines.slice(2).join("\n"),
          })
        }
      }
    }

    // Skills section
    if (title.includes("skill") || title.includes("technical")) {
      // Clean up skills - remove category prefixes like "Languages:", "Frameworks:"
      const skillText = content
        .replace(/(?:languages|frameworks|tools|databases|technologies|libraries|platforms|version control|other):\s*/gi, "")

      const skillList = skillText
        .split(/[,\n•·|]/)
        .map(s => s.trim())
        .filter(s => s.length > 0 && s.length < 50 && !s.match(/^[-–]\s*$/))

      profile.skills.push(...skillList)
    }
  }

  // Try to extract name from raw text if not found (usually at the top)
  if (!profile.personal.firstName && raw_text) {
    // Name is usually the first line or first prominent text
    const firstLines = raw_text.split("\n").slice(0, 5)
    for (const line of firstLines) {
      const trimmed = line.trim()
      // Look for a line that looks like a name (2-4 words, capitalized, no special chars)
      if (trimmed.match(/^[A-Z][a-z]+(\s+[A-Z][a-z]+){1,3}$/) && trimmed.length < 40) {
        const nameParts = trimmed.split(" ")
        profile.personal.firstName = nameParts[0]
        profile.personal.lastName = nameParts.slice(1).join(" ")
        break
      }
    }
  }

  // Try to extract email and phone from raw text if not found
  if (!profile.personal.email && raw_text) {
    const emailMatch = raw_text.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/)
    if (emailMatch) profile.personal.email = emailMatch[0]
  }

  if (!profile.personal.phone && raw_text) {
    const phoneMatch = raw_text.match(/(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}|\+\d{2}[-.\s]?\d{10}/)
    if (phoneMatch) profile.personal.phone = phoneMatch[0]
  }

  // Extract LinkedIn/GitHub from raw text if not found
  if (!profile.jobPreferences.linkedIn && raw_text) {
    const linkedInMatch = raw_text.match(/linkedin\.com\/in\/[a-zA-Z0-9_-]+/i)
    if (linkedInMatch) profile.jobPreferences.linkedIn = `https://${linkedInMatch[0]}`
  }

  if (!profile.jobPreferences.github && raw_text) {
    const githubMatch = raw_text.match(/github\.com\/[a-zA-Z0-9_-]+/i)
    if (githubMatch) profile.jobPreferences.github = `https://${githubMatch[0]}`
  }

  return profile
}

export function CreateProfileModal({ isOpen, onClose, onProfileCreated }: CreateProfileModalProps) {
  const [profileName, setProfileName] = useState("")
  const [selectedOption, setSelectedOption] = useState<"upload" | "scratch" | null>(null)
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [isParsing, setIsParsing] = useState(false)
  const [parseError, setParseError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const modalRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!isOpen) {
      setProfileName("")
      setSelectedOption(null)
      setUploadedFile(null)
      setIsParsing(false)
      setParseError(null)
      return
    }

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !isParsing) {
        onClose()
      }
    }

    document.addEventListener("keydown", handleEscape)
    document.body.style.overflow = "hidden"

    return () => {
      document.removeEventListener("keydown", handleEscape)
      document.body.style.overflow = "unset"
    }
  }, [isOpen, onClose, isParsing])

  const handleBackdropClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget && !isParsing) {
      onClose()
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setUploadedFile(file)
      setSelectedOption("upload")
      setParseError(null)
    }
  }

  const handleUploadClick = () => {
    fileInputRef.current?.click()
    setSelectedOption("upload")
  }

  const handleScratchClick = () => {
    setSelectedOption("scratch")
    setUploadedFile(null)
    setParseError(null)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!profileName.trim() || !selectedOption) return

    // If scratch mode, just pass empty profile
    if (selectedOption === "scratch") {
      if (onProfileCreated) {
        const emptyProfile = getEmptyProfile(profileName)
        onProfileCreated(profileName, selectedOption, emptyProfile)
      }
      onClose()
      return
    }

    // Upload mode - parse the resume
    if (selectedOption === "upload" && uploadedFile) {
      setIsParsing(true)
      setParseError(null)

      try {
        console.log("=== RESUME PARSING START ===")
        console.log("File name:", uploadedFile.name)
        console.log("File size:", uploadedFile.size, "bytes")
        console.log("File type:", uploadedFile.type)

        const parsedData = await parseResume(uploadedFile)

        if (!parsedData.success) {
          console.error("=== PARSING FAILED ===")
          console.error("Error:", parsedData.error)
          throw new Error(parsedData.error || "Failed to parse resume")
        }

        console.log("=== RAW PARSED DATA FROM SERVER ===")
        console.log("Metadata:", JSON.stringify(parsedData.data?.metadata, null, 2))
        console.log("Key-Values:", JSON.stringify(parsedData.data?.key_values, null, 2))
        console.log("Sections:", JSON.stringify(parsedData.data?.sections, null, 2))
        console.log("Raw text length:", parsedData.data?.raw_text?.length || 0, "characters")
        console.log("Raw text preview:", parsedData.data?.raw_text?.substring(0, 500))

        // Convert parsed data to ProfileData format
        const profileData = convertParsedResumeToProfileData(parsedData, profileName)

        console.log("=== CONVERTED PROFILE DATA ===")
        console.log("Name:", profileData.name)
        console.log("Personal:", JSON.stringify(profileData.personal, null, 2))
        console.log("Job Preferences:", JSON.stringify(profileData.jobPreferences, null, 2))
        console.log("Work Experience:", JSON.stringify(profileData.workExperience, null, 2))
        console.log("Education:", JSON.stringify(profileData.education, null, 2))
        console.log("Skills:", JSON.stringify(profileData.skills, null, 2))
        console.log("=== RESUME PARSING COMPLETE ===")

        // Store the parsed profile in localStorage for the view page
        localStorage.setItem("currentProfile", JSON.stringify(profileData))

        toast.success("Resume parsed successfully!")

        if (onProfileCreated) {
          onProfileCreated(profileName, selectedOption, profileData)
        }

        onClose()
      } catch (error) {
        console.error("Resume parsing error:", error)
        const errorMessage = error instanceof Error ? error.message : "Failed to parse resume. Please try again."
        setParseError(errorMessage)
        toast.error(errorMessage)
      } finally {
        setIsParsing(false)
      }
    }
  }

  if (!isOpen) return null

  return (
    <div
      ref={modalRef}
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50"
      onClick={handleBackdropClick}
    >
      <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto relative">
        {/* Loading Overlay */}
        {isParsing && (
          <div className="absolute inset-0 bg-white/90 z-10 flex flex-col items-center justify-center rounded-lg">
            <Loader2 className="w-12 h-12 text-blue-600 animate-spin mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Parsing Resume...</h3>
            <p className="text-sm text-gray-600 text-center px-4">
              Please wait while we extract information from your resume
            </p>
          </div>
        )}

        <div className="flex items-center justify-between p-4 md:p-6 border-b border-gray-200 sticky top-0 bg-white">
          <h2 className="text-xl md:text-2xl font-bold text-black">Create New Profile</h2>
          <button
            onClick={onClose}
            disabled={isParsing}
            className="text-gray-500 hover:text-gray-700 transition-colors p-1 disabled:opacity-50"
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
              className="w-full bg-white text-gray-900 placeholder:text-gray-400 border-gray-300"
              required
              disabled={isParsing}
            />
          </div>

          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-4">
              Create Profile From
            </label>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf"
              onChange={handleFileChange}
              className="hidden"
              disabled={isParsing}
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                type="button"
                onClick={handleUploadClick}
                disabled={isParsing}
                className={`flex flex-col items-center justify-center p-6 border-2 rounded-lg transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed ${
                  selectedOption === "upload"
                    ? "border-blue-500 bg-blue-50"
                    : "border-gray-200 hover:border-blue-500 hover:bg-blue-50"
                }`}
              >
                <div className="w-12 h-12 bg-gray-100 rounded-full flex items-center justify-center mb-3">
                  <Upload className="w-6 h-6 text-black" />
                </div>
                <h3 className="font-semibold text-black mb-1">Upload Resume</h3>
                <p className="text-sm text-gray-600 text-center">Import your existing resume (PDF)</p>
                {uploadedFile && (
                  <p className="text-xs text-blue-600 mt-2 truncate max-w-full px-2">
                    {uploadedFile.name}
                  </p>
                )}
              </button>

              <button
                type="button"
                onClick={handleScratchClick}
                disabled={isParsing}
                className={`flex flex-col items-center justify-center p-6 border-2 rounded-lg transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed ${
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

          {/* Error Message */}
          {parseError && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm text-red-700">{parseError}</p>
            </div>
          )}

          <div className="flex flex-col sm:flex-row justify-end gap-3 pt-4 border-t border-gray-200">
            <Button
              type="button"
              onClick={onClose}
              disabled={isParsing}
              className="px-6 bg-black text-white hover:bg-black/90 rounded-md w-full sm:w-auto disabled:opacity-50"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={!selectedOption || isParsing || (selectedOption === "upload" && !uploadedFile)}
              className="px-6 bg-[#0f172a] text-white hover:bg-[#0f172a]/90 disabled:opacity-50 disabled:cursor-not-allowed rounded-md w-full sm:w-auto flex items-center justify-center gap-2"
            >
              {isParsing ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Parsing...
                </>
              ) : (
                "Create Profile"
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}
