"use client"

import { useEffect, useState, useCallback } from "react"
import { AppLayout } from "@/components/app/AppLayout"
import { getProfile, GetProfileResponse, parseResume, submitProfile } from "@/lib/api"
import {
  Upload,
  Check,
  X,
  AlertCircle,
  User,
  Briefcase,
  GraduationCap,
  Code,
  Award,
  FileText,
  ChevronRight,
  Loader2,
  Sparkles,
  Plus,
  Trash2
} from "lucide-react"
import { GoogleOAuthConnect } from "@/components/app/GoogleOAuthConnect"
import { toast } from "sonner"

// Define profile sections with required/optional status
interface ProfileSection {
  id: string
  title: string
  icon: React.ReactNode
  required: boolean
  fields: ProfileField[]
}

interface ProfileField {
  key: string
  label: string
  type: "text" | "email" | "textarea" | "select"
  required: boolean
  placeholder?: string
  options?: string[]
}

interface ExperienceEntry {
  id: string
  currentRole: string
  currentCompany: string
  duration: string
  description: string
}

const PROFILE_SECTIONS: ProfileSection[] = [
  {
    id: "personal",
    title: "Personal Details",
    icon: <User className="w-5 h-5" />,
    required: true,
    fields: [
      { key: "firstName", label: "First Name", type: "text", required: true, placeholder: "John" },
      { key: "lastName", label: "Last Name", type: "text", required: true, placeholder: "Doe" },
      { key: "email", label: "Email Address", type: "email", required: true, placeholder: "john@example.com" },
      { key: "phone", label: "Phone Number", type: "text", required: true, placeholder: "+1 (555) 123-4567" },
      { key: "location", label: "Location", type: "text", required: false, placeholder: "San Francisco, CA" },
    ]
  },
  {
    id: "experience",
    title: "Work Experience",
    icon: <Briefcase className="w-5 h-5" />,
    required: true,
    fields: [
      { key: "currentRole", label: "Current/Recent Job Title", type: "text", required: true, placeholder: "Software Engineer" },
      { key: "currentCompany", label: "Company", type: "text", required: true, placeholder: "Google" },
      { key: "duration", label: "Duration", type: "text", required: false, placeholder: "2020 - Present" },
      { key: "description", label: "Description", type: "textarea", required: false, placeholder: "Describe your responsibilities..." },
    ]
  },
  {
    id: "education",
    title: "Education",
    icon: <GraduationCap className="w-5 h-5" />,
    required: true,
    fields: [
      { key: "degree", label: "Degree", type: "text", required: true, placeholder: "Bachelor's in Computer Science" },
      { key: "institution", label: "Institution", type: "text", required: true, placeholder: "Stanford University" },
      { key: "graduationYear", label: "Graduation Year", type: "text", required: false, placeholder: "2020" },
      { key: "gpa", label: "GPA (optional)", type: "text", required: false, placeholder: "3.8" },
    ]
  },
  {
    id: "skills",
    title: "Skills",
    icon: <Code className="w-5 h-5" />,
    required: true,
    fields: [
      { key: "skills", label: "Technical Skills", type: "textarea", required: true, placeholder: "React, TypeScript, Node.js, Python..." },
      { key: "languages", label: "Languages", type: "text", required: false, placeholder: "English, Spanish" },
    ]
  },
  {
    id: "certifications",
    title: "Certifications",
    icon: <Award className="w-5 h-5" />,
    required: false,
    fields: [
      { key: "certifications", label: "Certifications", type: "textarea", required: false, placeholder: "AWS Certified, Google Cloud Professional..." },
    ]
  },
  {
    id: "additional",
    title: "Additional Info",
    icon: <FileText className="w-5 h-5" />,
    required: false,
    fields: [
      { key: "expectedSalary", label: "Expected Salary", type: "text", required: false, placeholder: "$100K - $150K" },
      { key: "noticePeriod", label: "Notice Period", type: "text", required: false, placeholder: "2 weeks" },
      { key: "linkedIn", label: "LinkedIn URL", type: "text", required: false, placeholder: "https://linkedin.com/in/..." },
      { key: "portfolio", label: "Portfolio URL", type: "text", required: false, placeholder: "https://..." },
    ]
  }
]

interface SectionStatus {
  completed: number
  total: number
  requiredCompleted: number
  requiredTotal: number
  percentage: number
}

function calculateSectionStatus(
  section: ProfileSection,
  data: Record<string, string>,
  experiences?: ExperienceEntry[]
): SectionStatus {
  // Special handling for experience section
  if (section.id === "experience" && experiences) {
    const hasAnyExperience = experiences.some(exp =>
      exp.currentRole?.trim() || exp.currentCompany?.trim()
    )
    const requiredFieldsPerEntry = 2 // currentRole and currentCompany
    const filledRequiredFields = experiences.reduce((count, exp) => {
      return count + (exp.currentRole?.trim() ? 1 : 0) + (exp.currentCompany?.trim() ? 1 : 0)
    }, 0)
    const totalRequiredFields = experiences.length * requiredFieldsPerEntry

    return {
      completed: hasAnyExperience ? experiences.length : 0,
      total: experiences.length,
      requiredCompleted: filledRequiredFields,
      requiredTotal: totalRequiredFields,
      percentage: totalRequiredFields > 0
        ? Math.round((filledRequiredFields / totalRequiredFields) * 100)
        : 0
    }
  }

  const requiredFields = section.fields.filter(f => f.required)
  const requiredCompleted = requiredFields.filter(f => data[f.key]?.trim()).length

  const allFields = section.fields
  const totalCompleted = allFields.filter(f => data[f.key]?.trim()).length

  return {
    completed: totalCompleted,
    total: allFields.length,
    requiredCompleted,
    requiredTotal: requiredFields.length,
    percentage: requiredFields.length > 0
      ? Math.round((requiredCompleted / requiredFields.length) * 100)
      : totalCompleted > 0 ? 100 : 0
  }
}

export default function ProfilePage() {
  const [profileData, setProfileData] = useState<Record<string, string>>({})
  const [experienceEntries, setExperienceEntries] = useState<ExperienceEntry[]>([
    { id: '1', currentRole: '', currentCompany: '', duration: '', description: '' }
  ])
  const [isLoading, setIsLoading] = useState(true)
  const [hasProfile, setHasProfile] = useState(false)
  const [activeSection, setActiveSection] = useState<string | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)

  // Load existing profile
  useEffect(() => {
    async function fetchProfile() {
      try {
        const response = await getProfile()
        const { data, experiences } = convertApiToFormData(response)
        setProfileData(data)
        if (experiences.length > 0) {
          setExperienceEntries(experiences)
        }
        setHasProfile(true)
      } catch (err) {
        const msg = err instanceof Error ? err.message : ""
        if (!msg.includes("404") && !msg.includes("No profile")) {
          console.error("Failed to fetch profile:", err)
        }
      } finally {
        setIsLoading(false)
      }
    }
    fetchProfile()
  }, [])

  // Convert API response to form data format
  function convertApiToFormData(response: GetProfileResponse): { data: Record<string, string>, experiences: ExperienceEntry[] } {
    const data: Record<string, string> = {}
    const experiences: ExperienceEntry[] = []
    const profile = response.profile

    if (profile.personal_details) {
      const pd = profile.personal_details as Record<string, string>
      data.firstName = pd.first_name || ""
      data.lastName = pd.last_name || ""
    }

    if (profile.contact) {
      const c = profile.contact as Record<string, string>
      data.email = c.email || ""
      data.phone = c.phone || ""
      data.location = c.address || c.city || ""
      data.linkedIn = c.linkedin || ""
      data.portfolio = c.portfolio || ""
    }

    if (profile.work_experience) {
      const we = profile.work_experience as { entries?: Array<Record<string, string>> }
      if (we.entries && we.entries.length > 0) {
        we.entries.forEach((entry, index) => {
          experiences.push({
            id: String(index + 1),
            currentRole: entry.role || "",
            currentCompany: entry.company || "",
            duration: entry.duration || "",
            description: entry.description || ""
          })
        })
      }
    }

    if (profile.education) {
      const edu = profile.education as { entries?: Array<Record<string, string>> }
      if (edu.entries?.[0]) {
        data.degree = edu.entries[0].degree || ""
        data.institution = edu.entries[0].institution || ""
        data.graduationYear = edu.entries[0].duration || ""
        data.gpa = edu.entries[0].gpa || ""
      }
    }

    if (profile.skills) {
      const s = profile.skills as { list?: string[]; languages?: string[] }
      data.skills = s.list?.join(", ") || ""
      data.languages = s.languages?.join(", ") || ""
    }

    if (profile.certifications) {
      const cert = profile.certifications as { list?: string[] }
      data.certifications = cert.list?.join(", ") || ""
    }

    if (profile.other) {
      const o = profile.other as Record<string, string>
      data.expectedSalary = o.expected_salary || ""
      data.noticePeriod = o.notice_period || ""
    }

    return { data, experiences }
  }

  // Handle resume upload
  const handleResumeUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    setIsUploading(true)
    setUploadError(null)

    try {
      const result = await parseResume(file)

      if (result.success && result.data) {
        // Extract data from parsed resume
        const newData: Record<string, string> = { ...profileData }

        // Parse key-values
        result.data.key_values.forEach(kv => {
          const key = kv.key.toLowerCase()
          if (key.includes("name")) {
            const parts = kv.value.split(" ")
            if (parts.length >= 2) {
              newData.firstName = parts[0]
              newData.lastName = parts.slice(1).join(" ")
            }
          } else if (key.includes("email")) {
            newData.email = kv.value
          } else if (key.includes("phone")) {
            newData.phone = kv.value
          } else if (key.includes("location") || key.includes("address")) {
            newData.location = kv.value
          }
        })

        // Parse sections for more data
        result.data.sections.forEach(section => {
          const title = section.title.toLowerCase()
          if (title.includes("experience") || title.includes("work")) {
            if (!newData.description) {
              newData.description = section.content.slice(0, 500)
            }
          } else if (title.includes("education")) {
            // Try to extract education info
            const lines = section.content.split("\n").filter(l => l.trim())
            if (lines[0]) newData.degree = lines[0].slice(0, 100)
            if (lines[1]) newData.institution = lines[1].slice(0, 100)
          } else if (title.includes("skill")) {
            newData.skills = section.content.replace(/\n/g, ", ").slice(0, 500)
          } else if (title.includes("certification")) {
            newData.certifications = section.content.replace(/\n/g, ", ").slice(0, 500)
          }
        })

        setProfileData(newData)
        setHasProfile(true)
        toast.success("Resume parsed!", { description: "Your profile has been updated with resume data" })
      } else {
        setUploadError(result.error || "Failed to parse resume")
        toast.error("Failed to parse resume", { description: result.error || "Please try a different file" })
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Failed to upload resume"
      setUploadError(errorMessage)
      toast.error("Upload failed", { description: errorMessage })
    } finally {
      setIsUploading(false)
    }
  }

  // Handle field change
  const handleFieldChange = (key: string, value: string) => {
    setProfileData(prev => ({ ...prev, [key]: value }))
  }

  // Handle experience field change
  const handleExperienceChange = (id: string, field: keyof ExperienceEntry, value: string) => {
    setExperienceEntries(prev =>
      prev.map(exp => exp.id === id ? { ...exp, [field]: value } : exp)
    )
  }

  // Add new experience entry
  const addExperienceEntry = () => {
    const newId = String(Date.now())
    setExperienceEntries(prev => [
      ...prev,
      { id: newId, currentRole: '', currentCompany: '', duration: '', description: '' }
    ])
    toast.success("Experience added", { description: "Fill in your work experience details" })
  }

  // Remove experience entry
  const removeExperienceEntry = (id: string) => {
    if (experienceEntries.length > 1) {
      setExperienceEntries(prev => prev.filter(exp => exp.id !== id))
      toast.success("Experience removed")
    }
  }

  // Save profile
  const handleSave = async () => {
    setIsSaving(true)
    try {
      const apiData = {
        personal_details: {
          first_name: profileData.firstName,
          last_name: profileData.lastName,
        },
        contact: {
          email: profileData.email,
          phone: profileData.phone,
          address: profileData.location,
          linkedin: profileData.linkedIn,
          portfolio: profileData.portfolio,
        },
        work_experience: {
          entries: experienceEntries.map(exp => ({
            role: exp.currentRole,
            company: exp.currentCompany,
            duration: exp.duration,
            description: exp.description,
          }))
        },
        education: {
          entries: [{
            degree: profileData.degree,
            institution: profileData.institution,
            duration: profileData.graduationYear,
            gpa: profileData.gpa,
          }]
        },
        skills: {
          list: profileData.skills?.split(",").map(s => s.trim()).filter(Boolean) || [],
          languages: profileData.languages?.split(",").map(s => s.trim()).filter(Boolean) || [],
        },
        certifications: {
          list: profileData.certifications?.split(",").map(s => s.trim()).filter(Boolean) || [],
        },
        other: {
          expected_salary: profileData.expectedSalary,
          notice_period: profileData.noticePeriod,
        }
      }

      await submitProfile(apiData)
      setHasProfile(true)
      toast.success("Profile saved!", { description: "Your changes have been saved successfully" })
    } catch (err) {
      console.error("Failed to save profile:", err)
      toast.error("Save failed", { description: "Failed to save profile. Please try again." })
    } finally {
      setIsSaving(false)
    }
  }

  // Calculate overall progress
  const calculateOverallProgress = useCallback(() => {
    let totalRequired = 0
    let completedRequired = 0

    PROFILE_SECTIONS.filter(s => s.required).forEach(section => {
      const status = calculateSectionStatus(section, profileData, experienceEntries)
      totalRequired += status.requiredTotal
      completedRequired += status.requiredCompleted
    })

    return totalRequired > 0 ? Math.round((completedRequired / totalRequired) * 100) : 0
  }, [profileData, experienceEntries])

  // Find the section that needs the most attention
  const getIncompleteRequiredSection = useCallback(() => {
    for (const section of PROFILE_SECTIONS) {
      if (!section.required) continue
      const status = calculateSectionStatus(section, profileData, experienceEntries)
      if (status.requiredCompleted < status.requiredTotal) {
        return section.id
      }
    }
    return null
  }, [profileData, experienceEntries])

  const overallProgress = calculateOverallProgress()
  const incompleteSection = getIncompleteRequiredSection()

  if (isLoading) {
    return (
      <AppLayout>
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
        </div>
      </AppLayout>
    )
  }

  return (
    <AppLayout>
      <div className="max-w-5xl">
        {/* Header */}
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Profile</h1>
            <p className="text-gray-500 mt-1">Complete your profile to get better job matches</p>
          </div>
          <button
            onClick={handleSave}
            disabled={isSaving}
            className="px-6 py-2.5 bg-[#c5f82a] text-black rounded-xl font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50 flex items-center gap-2"
          >
            {isSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
            Save Profile
          </button>
        </div>

        {/* Overall Progress Card */}
        <div className="bg-gradient-to-r from-gray-900 to-gray-800 rounded-2xl p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-white font-semibold mb-1">Profile Completion</h2>
              <p className="text-gray-400 text-sm">
                {overallProgress === 100
                  ? "Your profile is complete!"
                  : "Complete all required sections to unlock more job matches"}
              </p>
            </div>
            <div className="text-right">
              <span className="text-4xl font-bold text-white">{overallProgress}%</span>
              <p className="text-sm text-gray-400">Complete</p>
            </div>
          </div>
          <div className="h-3 bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-[#c5f82a] rounded-full transition-all duration-500"
              style={{ width: `${overallProgress}%` }}
            />
          </div>
        </div>

        {/* Resume Upload Card */}
        {!hasProfile && (
          <div className="bg-white rounded-2xl p-6 border border-gray-100 mb-6">
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 bg-[#c5f82a]/20 rounded-xl flex items-center justify-center flex-shrink-0">
                <Sparkles className="w-6 h-6 text-[#9bc520]" />
              </div>
              <div className="flex-1">
                <h3 className="font-semibold text-gray-900 mb-1">Quick Start with Resume</h3>
                <p className="text-sm text-gray-500 mb-4">
                  Upload your resume and we'll automatically fill in your details. You can edit them afterwards.
                </p>
                <label className="inline-flex items-center gap-2 px-4 py-2.5 bg-gray-900 text-white rounded-xl font-medium hover:bg-gray-800 transition-colors cursor-pointer">
                  <Upload className="w-4 h-4" />
                  {isUploading ? "Parsing..." : "Upload Resume"}
                  <input
                    type="file"
                    accept=".pdf,.doc,.docx"
                    onChange={handleResumeUpload}
                    className="hidden"
                    disabled={isUploading}
                  />
                </label>
                {uploadError && (
                  <p className="text-sm text-red-500 mt-2 flex items-center gap-1">
                    <AlertCircle className="w-4 h-4" />
                    {uploadError}
                  </p>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Sections Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Section List */}
          <div className="lg:col-span-1 space-y-2">
            {PROFILE_SECTIONS.map(section => {
              const status = calculateSectionStatus(section, profileData, experienceEntries)
              const isComplete = section.required
                ? status.requiredCompleted === status.requiredTotal
                : status.completed > 0
              const isActive = activeSection === section.id

              return (
                <button
                  key={section.id}
                  onClick={() => setActiveSection(isActive ? null : section.id)}
                  className={`w-full flex items-center gap-3 p-4 rounded-xl transition-all text-left ${
                    isActive
                      ? "bg-gray-900 text-white"
                      : "bg-white border border-gray-100 hover:border-gray-200"
                  }`}
                >
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${
                    isActive
                      ? "bg-white/10"
                      : isComplete
                      ? "bg-green-100 text-green-600"
                      : section.required
                      ? "bg-red-50 text-red-500"
                      : "bg-gray-100 text-gray-400"
                  }`}>
                    {isComplete ? (
                      <Check className="w-5 h-5" />
                    ) : section.required ? (
                      <X className="w-5 h-5" />
                    ) : (
                      section.icon
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className={`font-medium text-sm ${isActive ? "text-white" : "text-gray-900"}`}>
                        {section.title}
                      </span>
                      {!section.required && (
                        <span className={`text-xs px-2 py-0.5 rounded-full ${
                          isActive ? "bg-white/20 text-white" : "bg-gray-100 text-gray-500"
                        }`}>
                          Optional
                        </span>
                      )}
                    </div>
                    <p className={`text-xs mt-0.5 ${isActive ? "text-gray-300" : "text-gray-500"}`}>
                      {section.id === "experience"
                        ? `${experienceEntries.length} ${experienceEntries.length === 1 ? 'entry' : 'entries'}`
                        : `${status.completed}/${status.total} fields filled`
                      }
                    </p>
                  </div>
                  <ChevronRight className={`w-5 h-5 flex-shrink-0 transition-transform ${
                    isActive ? "rotate-90 text-white" : "text-gray-400"
                  }`} />
                </button>
              )
            })}
          </div>

          {/* Active Section Form */}
          <div className="lg:col-span-2">
            {activeSection ? (
              <div className="bg-white rounded-2xl p-6 border border-gray-100">
                {(() => {
                  const section = PROFILE_SECTIONS.find(s => s.id === activeSection)!
                  const status = calculateSectionStatus(section, profileData, experienceEntries)

                  return (
                    <>
                      <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 bg-gray-100 rounded-xl flex items-center justify-center">
                            {section.icon}
                          </div>
                          <div>
                            <h3 className="font-semibold text-gray-900">{section.title}</h3>
                            <p className="text-sm text-gray-500">
                              {section.required ? "Required section" : "Optional section"}
                            </p>
                          </div>
                        </div>
                        <div className="text-right">
                          <span className={`text-2xl font-bold ${
                            status.percentage === 100 ? "text-green-600" : "text-gray-900"
                          }`}>
                            {status.percentage}%
                          </span>
                        </div>
                      </div>

                      {/* Special handling for experience section */}
                      {section.id === "experience" ? (
                        <div className="space-y-6">
                          {experienceEntries.map((experience, index) => (
                            <div key={experience.id} className="p-4 border border-gray-200 rounded-xl relative">
                              {experienceEntries.length > 1 && (
                                <button
                                  onClick={() => removeExperienceEntry(experience.id)}
                                  className="absolute top-4 right-4 p-2 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                                  title="Remove this experience"
                                >
                                  <Trash2 className="w-4 h-4" />
                                </button>
                              )}
                              <h4 className="text-sm font-medium text-gray-700 mb-4">
                                Experience {index + 1}
                              </h4>
                              <div className="space-y-4">
                                <div>
                                  <label className="block text-sm font-medium text-gray-700 mb-1">
                                    Job Title <span className="text-red-500 ml-1">*</span>
                                  </label>
                                  <input
                                    type="text"
                                    value={experience.currentRole}
                                    onChange={(e) => handleExperienceChange(experience.id, 'currentRole', e.target.value)}
                                    placeholder="Software Engineer"
                                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent placeholder:text-gray-400 text-gray-900 bg-white"
                                  />
                                </div>
                                <div>
                                  <label className="block text-sm font-medium text-gray-700 mb-1">
                                    Company <span className="text-red-500 ml-1">*</span>
                                  </label>
                                  <input
                                    type="text"
                                    value={experience.currentCompany}
                                    onChange={(e) => handleExperienceChange(experience.id, 'currentCompany', e.target.value)}
                                    placeholder="Google"
                                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent placeholder:text-gray-400 text-gray-900 bg-white"
                                  />
                                </div>
                                <div>
                                  <label className="block text-sm font-medium text-gray-700 mb-1">
                                    Duration
                                  </label>
                                  <input
                                    type="text"
                                    value={experience.duration}
                                    onChange={(e) => handleExperienceChange(experience.id, 'duration', e.target.value)}
                                    placeholder="2020 - Present"
                                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent placeholder:text-gray-400 text-gray-900 bg-white"
                                  />
                                </div>
                                <div>
                                  <label className="block text-sm font-medium text-gray-700 mb-1">
                                    Description
                                  </label>
                                  <textarea
                                    value={experience.description}
                                    onChange={(e) => handleExperienceChange(experience.id, 'description', e.target.value)}
                                    placeholder="Describe your responsibilities..."
                                    rows={3}
                                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent resize-none placeholder:text-gray-400 text-gray-900 bg-white"
                                  />
                                </div>
                              </div>
                            </div>
                          ))}
                          <button
                            onClick={addExperienceEntry}
                            className="w-full py-3 border-2 border-dashed border-gray-300 rounded-xl text-gray-600 hover:border-[#c5f82a] hover:text-[#9bc520] transition-colors flex items-center justify-center gap-2 font-medium"
                          >
                            <Plus className="w-5 h-5" />
                            Add Another Experience
                          </button>
                        </div>
                      ) : (
                        <div className="space-y-4">
                          {section.fields.map(field => (
                            <div key={field.key}>
                              <label className="block text-sm font-medium text-gray-700 mb-1">
                                {field.label}
                                {field.required && <span className="text-red-500 ml-1">*</span>}
                              </label>
                              {field.type === "textarea" ? (
                                <textarea
                                  value={profileData[field.key] || ""}
                                  onChange={(e) => handleFieldChange(field.key, e.target.value)}
                                  placeholder={field.placeholder}
                                  rows={3}
                                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent resize-none placeholder:text-gray-400 text-gray-900 bg-white"
                                />
                              ) : field.type === "select" ? (
                                <select
                                  value={profileData[field.key] || ""}
                                  onChange={(e) => handleFieldChange(field.key, e.target.value)}
                                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent bg-white text-gray-900"
                                >
                                  <option value="">Select...</option>
                                  {field.options?.map(opt => (
                                    <option key={opt} value={opt}>{opt}</option>
                                  ))}
                                </select>
                              ) : (
                                <input
                                  type={field.type}
                                  value={profileData[field.key] || ""}
                                  onChange={(e) => handleFieldChange(field.key, e.target.value)}
                                  placeholder={field.placeholder}
                                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent placeholder:text-gray-400"
                                />
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </>
                  )
                })()}
              </div>
            ) : (
              <div className="bg-white rounded-2xl p-8 border border-gray-100 text-center">
                <div className="w-16 h-16 bg-gray-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                  <User className="w-8 h-8 text-gray-400" />
                </div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  Select a section to edit
                </h3>
                <p className="text-gray-500 mb-4">
                  Click on any section from the left to start filling in your details
                </p>
                {incompleteSection && (
                  <button
                    onClick={() => setActiveSection(incompleteSection)}
                    className="inline-flex items-center gap-2 px-4 py-2 bg-[#c5f82a] text-black rounded-xl font-medium hover:bg-[#b5e825] transition-colors"
                  >
                    <AlertCircle className="w-4 h-4" />
                    Complete {PROFILE_SECTIONS.find(s => s.id === incompleteSection)?.title}
                  </button>
                )}
              </div>
            )}
          </div>

          {/* Google OAuth Integration */}
          <div className="mt-6">
            <GoogleOAuthConnect />
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
