"use client"

import { useState, useEffect } from "react"
import { ChevronRight, ChevronLeft, Check, User, Briefcase, GraduationCap, Code, Target, Upload } from "lucide-react"
import { submitProfile } from "@/lib/api"
import { useRouter } from "next/navigation"

interface Step {
  id: string
  title: string
  description: string
  icon: React.ReactNode
  fields: Field[]
}

interface Field {
  key: string
  label: string
  type: "text" | "email" | "textarea" | "select" | "file"
  placeholder?: string
  options?: string[]
  required?: boolean
}

const STEPS: Step[] = [
  {
    id: "personal",
    title: "Personal Details",
    description: "Let's start with the basics",
    icon: <User className="w-6 h-6" />,
    fields: [
      { key: "firstName", label: "First Name", type: "text", placeholder: "John", required: true },
      { key: "lastName", label: "Last Name", type: "text", placeholder: "Doe", required: true },
      { key: "email", label: "Email", type: "email", placeholder: "john@example.com", required: true },
      { key: "phone", label: "Phone Number", type: "text", placeholder: "+1 (555) 123-4567" },
      { key: "location", label: "Location", type: "text", placeholder: "San Francisco, CA" },
    ]
  },
  {
    id: "experience",
    title: "Work Experience",
    description: "Tell us about your professional background",
    icon: <Briefcase className="w-6 h-6" />,
    fields: [
      { key: "currentRole", label: "Current/Recent Job Title", type: "text", placeholder: "Software Engineer" },
      { key: "currentCompany", label: "Company", type: "text", placeholder: "Google" },
      { key: "yearsExperience", label: "Years of Experience", type: "select", options: ["0-1 years", "1-3 years", "3-5 years", "5-10 years", "10+ years"] },
      { key: "workDescription", label: "Brief Description", type: "textarea", placeholder: "Describe your key responsibilities and achievements..." },
    ]
  },
  {
    id: "education",
    title: "Education",
    description: "Share your educational background",
    icon: <GraduationCap className="w-6 h-6" />,
    fields: [
      { key: "degree", label: "Highest Degree", type: "select", options: ["High School", "Associate's", "Bachelor's", "Master's", "PhD", "Other"] },
      { key: "fieldOfStudy", label: "Field of Study", type: "text", placeholder: "Computer Science" },
      { key: "institution", label: "Institution", type: "text", placeholder: "Stanford University" },
      { key: "graduationYear", label: "Graduation Year", type: "text", placeholder: "2020" },
    ]
  },
  {
    id: "skills",
    title: "Skills",
    description: "What are you great at?",
    icon: <Code className="w-6 h-6" />,
    fields: [
      { key: "skills", label: "Top Skills (comma separated)", type: "textarea", placeholder: "React, TypeScript, Node.js, Python, AWS..." },
      { key: "languages", label: "Languages Spoken", type: "text", placeholder: "English, Spanish" },
      { key: "certifications", label: "Certifications (optional)", type: "textarea", placeholder: "AWS Certified, Google Cloud Professional..." },
    ]
  },
  {
    id: "preferences",
    title: "Job Preferences",
    description: "Help us find the perfect match",
    icon: <Target className="w-6 h-6" />,
    fields: [
      { key: "desiredRole", label: "Desired Job Title", type: "text", placeholder: "Senior Software Engineer" },
      { key: "expectedSalary", label: "Expected Salary Range", type: "select", options: ["$50K-75K", "$75K-100K", "$100K-150K", "$150K-200K", "$200K+"] },
      { key: "workType", label: "Preferred Work Type", type: "select", options: ["Remote", "On-site", "Hybrid", "No Preference"] },
      { key: "willingToRelocate", label: "Willing to Relocate?", type: "select", options: ["Yes", "No", "Maybe"] },
    ]
  },
  {
    id: "resume",
    title: "Resume Upload",
    description: "Almost done! Upload your resume",
    icon: <Upload className="w-6 h-6" />,
    fields: [
      { key: "resume", label: "Upload Resume (PDF)", type: "file" },
    ]
  }
]

export function ProfileOnboarding() {
  const router = useRouter()
  const [currentStep, setCurrentStep] = useState(0)
  const [formData, setFormData] = useState<Record<string, string>>({})
  const [resumeFile, setResumeFile] = useState<File | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [completedSteps, setCompletedSteps] = useState<Set<number>>(new Set())

  // Load saved progress
  useEffect(() => {
    const saved = localStorage.getItem("profileOnboardingData")
    if (saved) {
      try {
        const parsed = JSON.parse(saved)
        setFormData(parsed.formData || {})
        setCurrentStep(parsed.currentStep || 0)
        setCompletedSteps(new Set(parsed.completedSteps || []))
      } catch {
        // Ignore errors
      }
    }
  }, [])

  // Save progress
  useEffect(() => {
    localStorage.setItem("profileOnboardingData", JSON.stringify({
      formData,
      currentStep,
      completedSteps: Array.from(completedSteps)
    }))
  }, [formData, currentStep, completedSteps])

  const handleInputChange = (key: string, value: string) => {
    setFormData(prev => ({ ...prev, [key]: value }))
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setResumeFile(file)
    }
  }

  const isStepValid = () => {
    const step = STEPS[currentStep]
    const requiredFields = step.fields.filter(f => f.required)
    return requiredFields.every(f => formData[f.key]?.trim())
  }

  const handleNext = () => {
    setCompletedSteps(prev => new Set([...prev, currentStep]))
    if (currentStep < STEPS.length - 1) {
      setCurrentStep(currentStep + 1)
    }
  }

  const handlePrevious = () => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1)
    }
  }

  const handleSkip = () => {
    if (currentStep < STEPS.length - 1) {
      setCurrentStep(currentStep + 1)
    }
  }

  const handleSubmit = async () => {
    setIsSubmitting(true)
    try {
      // Convert form data to API format
      const profileData = {
        personal_details: {
          first_name: formData.firstName,
          last_name: formData.lastName,
          gender: "",
          citizenship: ""
        },
        contact: {
          email: formData.email,
          phone: formData.phone,
          address: formData.location,
          city: "",
          state: "",
          zip_code: "",
          country: "",
          linkedin: "",
          github: "",
          portfolio: "",
        },
        education: {
          entries: [{
            degree: formData.degree,
            institution: formData.institution,
            location: "",
            duration: formData.graduationYear,
            gpa: "",
          }]
        },
        work_experience: {
          entries: [{
            role: formData.currentRole,
            company: formData.currentCompany,
            location: "",
            duration: formData.yearsExperience,
            description: formData.workDescription,
          }]
        },
        skills: {
          list: formData.skills?.split(",").map(s => s.trim()).filter(Boolean) || [],
          languages: formData.languages?.split(",").map(s => s.trim()).filter(Boolean) || [],
        },
        certifications: {
          list: formData.certifications?.split(",").map(s => s.trim()).filter(Boolean) || [],
        },
        other: {
          expected_salary: formData.expectedSalary,
          willing_to_relocate: formData.willingToRelocate,
          total_experience: formData.yearsExperience,
        }
      }

      await submitProfile(profileData)

      // Clear saved progress
      localStorage.removeItem("profileOnboardingData")

      // Redirect to dashboard
      router.push("/dashboard")
    } catch (error) {
      console.error("Failed to submit profile:", error)
      alert("Failed to save profile. Please try again.")
    } finally {
      setIsSubmitting(false)
    }
  }

  const step = STEPS[currentStep]
  const progress = ((currentStep + 1) / STEPS.length) * 100

  return (
    <div className="min-h-screen bg-[#f8f9fa] flex">
      {/* Left Sidebar - Progress */}
      <div className="w-80 bg-white border-r border-gray-200 p-6 hidden lg:block">
        <div className="mb-8">
          <div className="flex items-center gap-2 mb-6">
            <div className="w-8 h-8 bg-[#c5f82a] rounded-lg flex items-center justify-center">
              <span className="text-black font-bold text-sm">CR</span>
            </div>
            <span className="text-xl font-bold text-gray-900">ChillReach</span>
          </div>
          <h2 className="text-lg font-semibold text-gray-900 mb-2">Complete Your Profile</h2>
          <p className="text-sm text-gray-500">This helps us find the best jobs for you</p>
        </div>

        {/* Progress Steps */}
        <div className="space-y-2">
          {STEPS.map((s, index) => (
            <button
              key={s.id}
              onClick={() => setCurrentStep(index)}
              className={`w-full flex items-center gap-3 p-3 rounded-xl transition-all ${
                index === currentStep
                  ? "bg-[#c5f82a] text-black"
                  : completedSteps.has(index)
                  ? "bg-green-50 text-green-700"
                  : "text-gray-500 hover:bg-gray-50"
              }`}
            >
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                index === currentStep
                  ? "bg-black/10"
                  : completedSteps.has(index)
                  ? "bg-green-500 text-white"
                  : "bg-gray-100"
              }`}>
                {completedSteps.has(index) ? (
                  <Check className="w-4 h-4" />
                ) : (
                  <span className="text-sm font-medium">{index + 1}</span>
                )}
              </div>
              <span className="text-sm font-medium">{s.title}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        {/* Progress Bar (Mobile) */}
        <div className="lg:hidden p-4 bg-white border-b border-gray-200">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-gray-900">Step {currentStep + 1} of {STEPS.length}</span>
            <span className="text-sm text-gray-500">{Math.round(progress)}%</span>
          </div>
          <div className="h-2 bg-gray-200 rounded-full">
            <div
              className="h-2 bg-[#c5f82a] rounded-full transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {/* Form Content */}
        <div className="flex-1 flex items-center justify-center p-6">
          <div className="w-full max-w-lg">
            {/* Step Header */}
            <div className="text-center mb-8">
              <div className="w-16 h-16 bg-[#c5f82a] rounded-2xl flex items-center justify-center mx-auto mb-4">
                {step.icon}
              </div>
              <h1 className="text-2xl font-bold text-gray-900 mb-2">{step.title}</h1>
              <p className="text-gray-500">{step.description}</p>
            </div>

            {/* Form Fields */}
            <div className="space-y-4">
              {step.fields.map((field) => (
                <div key={field.key}>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    {field.label}
                    {field.required && <span className="text-red-500 ml-1">*</span>}
                  </label>

                  {field.type === "text" || field.type === "email" ? (
                    <input
                      type={field.type}
                      value={formData[field.key] || ""}
                      onChange={(e) => handleInputChange(field.key, e.target.value)}
                      placeholder={field.placeholder}
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent text-gray-900 bg-white placeholder:text-gray-400"
                    />
                  ) : field.type === "textarea" ? (
                    <textarea
                      value={formData[field.key] || ""}
                      onChange={(e) => handleInputChange(field.key, e.target.value)}
                      placeholder={field.placeholder}
                      rows={3}
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent resize-none text-gray-900 bg-white placeholder:text-gray-400"
                    />
                  ) : field.type === "select" ? (
                    <select
                      value={formData[field.key] || ""}
                      onChange={(e) => handleInputChange(field.key, e.target.value)}
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent bg-white text-gray-900 placeholder:text-gray-400"
                    >
                      <option value="">Select...</option>
                      {field.options?.map(opt => (
                        <option key={opt} value={opt}>{opt}</option>
                      ))}
                    </select>
                  ) : field.type === "file" ? (
                    <div className="border-2 border-dashed border-gray-200 rounded-xl p-8 text-center hover:border-[#c5f82a] transition-colors">
                      <input
                        type="file"
                        accept=".pdf,.doc,.docx"
                        onChange={handleFileChange}
                        className="hidden"
                        id="resume-upload"
                      />
                      <label htmlFor="resume-upload" className="cursor-pointer">
                        <Upload className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                        {resumeFile ? (
                          <p className="text-sm text-[#c5f82a] font-medium">{resumeFile.name}</p>
                        ) : (
                          <p className="text-sm text-gray-500">
                            Click to upload or drag and drop
                            <br />
                            <span className="text-xs">PDF, DOC, DOCX (max 5MB)</span>
                          </p>
                        )}
                      </label>
                    </div>
                  ) : null}
                </div>
              ))}
            </div>

            {/* Navigation */}
            <div className="flex items-center justify-between mt-8">
              <button
                onClick={handlePrevious}
                disabled={currentStep === 0}
                className="flex items-center gap-2 px-4 py-2 text-gray-600 hover:text-gray-900 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft className="w-5 h-5" />
                Back
              </button>

              <div className="flex items-center gap-3">
                {currentStep < STEPS.length - 1 && (
                  <button
                    onClick={handleSkip}
                    className="px-4 py-2 text-gray-500 hover:text-gray-900"
                  >
                    Skip for now
                  </button>
                )}

                {currentStep === STEPS.length - 1 ? (
                  <button
                    onClick={handleSubmit}
                    disabled={isSubmitting}
                    className="flex items-center gap-2 px-6 py-3 bg-[#c5f82a] text-black rounded-xl font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50"
                  >
                    {isSubmitting ? "Saving..." : "Complete Profile"}
                    <Check className="w-5 h-5" />
                  </button>
                ) : (
                  <button
                    onClick={handleNext}
                    className="flex items-center gap-2 px-6 py-3 bg-[#c5f82a] text-black rounded-xl font-medium hover:bg-[#b5e825] transition-colors"
                  >
                    Continue
                    <ChevronRight className="w-5 h-5" />
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
