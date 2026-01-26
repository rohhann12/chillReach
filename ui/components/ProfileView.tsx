"use client"

import { useState, useMemo } from "react"
import { useRouter } from "next/navigation"
import { ArrowLeft, Lock, Download, Upload, Edit, ChevronUp, ChevronDown, Check, AlertCircle, Plus, Save, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { ProfileSection } from "./ProfileSection"
import { EditSectionModal, FieldConfig } from "./EditSectionModal"
import { ProfileData } from "@/types/profile"
import { calculateProfileCompletion } from "@/utils/profileCompletion"
import { submitProfile, SectionedProfileData } from "@/lib/api"
import { toast } from "sonner"

interface ProfileViewProps {
  profileData: ProfileData
  onBack: () => void
  onProfileUpdate?: (updatedProfile: ProfileData) => void
}

// Field configurations for each section
const personalFields: FieldConfig[] = [
  { key: "firstName", label: "First Name" },
  { key: "lastName", label: "Last Name" },
  { key: "gender", label: "Gender", type: "select", options: ["Male", "Female", "Non-binary", "Prefer not to say"] },
  { key: "email", label: "Email", type: "email" },
  { key: "phone", label: "Phone", type: "tel" },
  { key: "address", label: "Address" },
  { key: "city", label: "City" },
  { key: "state", label: "State" },
  { key: "zipCode", label: "Zip Code" },
  { key: "country", label: "Country" },
  { key: "citizenship", label: "Citizenship" },
]

const jobPreferencesFields: FieldConfig[] = [
  { key: "linkedIn", label: "LinkedIn URL" },
  { key: "twitter", label: "Twitter URL" },
  { key: "github", label: "GitHub URL" },
  { key: "portfolio", label: "Portfolio URL" },
  { key: "otherUrl", label: "Other URL" },
  { key: "currentSalary", label: "Current Salary" },
  { key: "expectedSalary", label: "Expected Salary" },
  { key: "noticePeriod", label: "Notice Period" },
  { key: "totalExperience", label: "Total Experience" },
  { key: "expectedJoiningDate", label: "Expected Joining Date" },
  { key: "companiesToExclude", label: "Companies to Exclude" },
  { key: "willingToRelocate", label: "Willing to Relocate", type: "select", options: ["Yes", "No", "Maybe"] },
  { key: "drivingLicense", label: "Driving License", type: "select", options: ["Yes", "No"] },
  { key: "visaRequirement", label: "Visa Requirement" },
  { key: "authorizedWorkCountries", label: "Authorized Work Countries" },
  { key: "veteranStatus", label: "Veteran Status", type: "select", options: ["Yes", "No", "Prefer not to say"] },
  { key: "disability", label: "Disability", type: "select", options: ["Yes", "No", "Prefer not to say"] },
]

// Convert frontend ProfileData to backend SectionedProfileData format
function convertToSectionedProfile(profile: ProfileData): SectionedProfileData {
  return {
    personal_details: {
      first_name: profile.personal.firstName,
      last_name: profile.personal.lastName,
      gender: profile.personal.gender,
      citizenship: profile.personal.citizenship,
    },
    contact: {
      email: profile.personal.email,
      phone: profile.personal.phone,
      address: profile.personal.address,
      city: profile.personal.city,
      state: profile.personal.state,
      zip_code: profile.personal.zipCode,
      country: profile.personal.country,
      linkedin: profile.jobPreferences.linkedIn,
      twitter: profile.jobPreferences.twitter,
      github: profile.jobPreferences.github,
      portfolio: profile.jobPreferences.portfolio,
      other_url: profile.jobPreferences.otherUrl,
    },
    education: {
      entries: profile.education.map(edu => ({
        degree: edu.degree,
        institution: edu.institution,
        location: edu.location,
        duration: edu.duration,
        gpa: edu.gpa,
      })),
    },
    work_experience: {
      entries: profile.workExperience.map(exp => ({
        role: exp.role,
        company: exp.company,
        location: exp.location,
        duration: exp.duration,
        description: exp.description,
      })),
    },
    skills: {
      list: profile.skills,
      languages: profile.languages,
    },
    certifications: {
      list: profile.certifications,
    },
    projects: {
      achievements: profile.achievements,
    },
    disclosures: {
      race_ethnicity: profile.additional.raceEthnicity,
      security_clearance: profile.additional.securityClearance,
      veteran_status: profile.jobPreferences.veteranStatus,
      disability: profile.jobPreferences.disability,
    },
    other: {
      current_salary: profile.jobPreferences.currentSalary,
      expected_salary: profile.jobPreferences.expectedSalary,
      notice_period: profile.jobPreferences.noticePeriod,
      total_experience: profile.jobPreferences.totalExperience,
      expected_joining_date: profile.jobPreferences.expectedJoiningDate,
      companies_to_exclude: profile.jobPreferences.companiesToExclude,
      willing_to_relocate: profile.jobPreferences.willingToRelocate,
      driving_license: profile.jobPreferences.drivingLicense,
      visa_requirement: profile.jobPreferences.visaRequirement,
      authorized_work_countries: profile.jobPreferences.authorizedWorkCountries,
    },
  }
}

const formatValue = (value: string): string => {
  return value.trim() || "-"
}

const formatValueOrNotSpecified = (value: string): string => {
  return value.trim() || "Not specified"
}

export function ProfileView({ profileData: initialProfileData, onBack, onProfileUpdate }: ProfileViewProps) {
  const router = useRouter()
  const [profileData, setProfileData] = useState<ProfileData>(initialProfileData)
  const [editingSection, setEditingSection] = useState<string | null>(null)

  const completionPercentage = useMemo(() => {
    return calculateProfileCompletion(profileData)
  }, [profileData])

  const handleBack = () => {
    if (onBack) {
      onBack()
    } else {
      router.push("/")
    }
  }

  const hasWorkExperience = profileData.workExperience.length > 0
  const hasEducation = profileData.education.length > 0
  const hasSkills = profileData.skills.length > 0
  const hasLanguages = profileData.languages.length > 0
  const hasAchievements = profileData.achievements.length > 0
  const hasCertifications = profileData.certifications.length > 0

  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({
    overview: true,
    personal: true,
    jobPreferences: true,
    workExperience: true,
    education: true,
    skills: true,
    languages: false,
    achievements: false,
    certifications: false,
  })

  const [isSaving, setIsSaving] = useState(false)
  const [saveStatus, setSaveStatus] = useState<{ type: "success" | "error"; message: string } | null>(null)

  const toggleSection = (section: string) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }))
  }

  const handleEditSection = (section: string) => {
    setEditingSection(section)
  }

  const handleSaveSection = (section: string, data: Record<string, string>) => {
    const updatedProfile = { ...profileData }

    if (section === "personal") {
      updatedProfile.personal = {
        ...updatedProfile.personal,
        firstName: data.firstName || "",
        lastName: data.lastName || "",
        gender: data.gender || "",
        email: data.email || "",
        phone: data.phone || "",
        address: data.address || "",
        city: data.city || "",
        state: data.state || "",
        zipCode: data.zipCode || "",
        country: data.country || "",
        citizenship: data.citizenship || "",
      }
    } else if (section === "jobPreferences") {
      updatedProfile.jobPreferences = {
        ...updatedProfile.jobPreferences,
        linkedIn: data.linkedIn || "",
        twitter: data.twitter || "",
        github: data.github || "",
        portfolio: data.portfolio || "",
        otherUrl: data.otherUrl || "",
        currentSalary: data.currentSalary || "",
        expectedSalary: data.expectedSalary || "",
        noticePeriod: data.noticePeriod || "",
        totalExperience: data.totalExperience || "",
        expectedJoiningDate: data.expectedJoiningDate || "",
        companiesToExclude: data.companiesToExclude || "",
        willingToRelocate: data.willingToRelocate || "",
        drivingLicense: data.drivingLicense || "",
        visaRequirement: data.visaRequirement || "",
        authorizedWorkCountries: data.authorizedWorkCountries || "",
        veteranStatus: data.veteranStatus || "",
        disability: data.disability || "",
      }
    } else if (section === "skills") {
      // Skills are comma-separated
      updatedProfile.skills = data.skills ? data.skills.split(",").map(s => s.trim()).filter(s => s) : []
    } else if (section === "languages") {
      updatedProfile.languages = data.languages ? data.languages.split(",").map(s => s.trim()).filter(s => s) : []
    } else if (section === "achievements") {
      updatedProfile.achievements = data.achievements ? data.achievements.split("\n").map(s => s.trim()).filter(s => s) : []
    } else if (section === "certifications") {
      updatedProfile.certifications = data.certifications ? data.certifications.split("\n").map(s => s.trim()).filter(s => s) : []
    }

    setProfileData(updatedProfile)
    localStorage.setItem("currentProfile", JSON.stringify(updatedProfile))

    if (onProfileUpdate) {
      onProfileUpdate(updatedProfile)
    }

    setEditingSection(null)

    // Show success toast
    const sectionName = section === "personal" ? "Personal Information" :
                        section === "jobPreferences" ? "Job Preferences" :
                        section === "skills" ? "Skills" :
                        section === "languages" ? "Languages" :
                        section === "achievements" ? "Achievements" :
                        section === "certifications" ? "Certifications" : "Section"
    toast.success(`${sectionName} updated successfully!`)
  }

  const getEditModalData = (section: string): Record<string, string> => {
    if (section === "personal") {
      return { ...profileData.personal }
    } else if (section === "jobPreferences") {
      return { ...profileData.jobPreferences }
    } else if (section === "skills") {
      return { skills: profileData.skills.join(", ") }
    } else if (section === "languages") {
      return { languages: profileData.languages.join(", ") }
    } else if (section === "achievements") {
      return { achievements: profileData.achievements.join("\n") }
    } else if (section === "certifications") {
      return { certifications: profileData.certifications.join("\n") }
    }
    return {}
  }

  const getEditModalFields = (section: string): FieldConfig[] => {
    if (section === "personal") return personalFields
    if (section === "jobPreferences") return jobPreferencesFields
    if (section === "skills") return [{ key: "skills", label: "Skills (comma-separated)", type: "textarea" as const }]
    if (section === "languages") return [{ key: "languages", label: "Languages (comma-separated)", type: "textarea" as const }]
    if (section === "achievements") return [{ key: "achievements", label: "Achievements (one per line)", type: "textarea" as const }]
    if (section === "certifications") return [{ key: "certifications", label: "Certifications (one per line)", type: "textarea" as const }]
    return []
  }

  const handleSaveProfile = async () => {
    setIsSaving(true)
    setSaveStatus(null)

    try {
      const sectionedProfile = convertToSectionedProfile(profileData)
      const result = await submitProfile(sectionedProfile)
      setSaveStatus({ type: "success", message: result.message || "Profile saved successfully!" })
      // Also update localStorage
      localStorage.setItem("currentProfile", JSON.stringify(profileData))
      toast.success("Profile saved to server!")
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Failed to save profile. Please try again."
      setSaveStatus({
        type: "error",
        message: errorMessage
      })
      toast.error(errorMessage)
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-100">
      <main className="max-w-6xl mx-auto pt-6 pb-16 px-4 md:px-8">
        <div className="flex items-center justify-between mb-6">
          <button
            onClick={handleBack}
            className="flex items-center gap-2 text-gray-700 hover:text-black transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Profiles</span>
          </button>
          <div className="flex items-center gap-3">
            <Button
              onClick={handleSaveProfile}
              disabled={isSaving}
              className="bg-green-600 text-white hover:bg-green-700 rounded-md px-4 py-2 flex items-center gap-2 disabled:opacity-50"
            >
              {isSaving ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              {isSaving ? "Saving..." : "Save Profile"}
            </Button>
          </div>
        </div>

        {/* Save Status Message */}
        {saveStatus && (
          <div className={`mb-6 p-4 rounded-lg flex items-center gap-2 ${
            saveStatus.type === "success"
              ? "bg-green-50 border border-green-200 text-green-800"
              : "bg-red-50 border border-red-200 text-red-800"
          }`}>
            {saveStatus.type === "success" ? (
              <Check className="w-5 h-5 text-green-600" />
            ) : (
              <AlertCircle className="w-5 h-5 text-red-600" />
            )}
            <span>{saveStatus.message}</span>
            <button
              onClick={() => setSaveStatus(null)}
              className="ml-auto text-gray-500 hover:text-gray-700"
            >
              ×
            </button>
          </div>
        )}

        {/* Profile Overview */}
        <ProfileSection
          title="Profile Overview"
          subtitle={profileData.name}
          status="info"
          isExpanded={expandedSections.overview}
          onToggle={() => toggleSection("overview")}
          showEdit={false}
        >
          <div className="space-y-4">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-gray-700">Profile Completion: {completionPercentage}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2.5">
                <div className="bg-yellow-400 h-2.5 rounded-full" style={{ width: `${completionPercentage}%` }}></div>
              </div>
            </div>
            <p className="text-sm text-gray-600">
              Check the sections below to verify your parsed resume data and enhance your profile with additional information.
            </p>
            <div className="flex flex-wrap gap-3">
              <Button variant="outline" className="flex items-center gap-2">
                <Download className="w-4 h-4" />
                Download Resume
              </Button>
              <Button className="bg-[#0f172a] text-white hover:bg-[#0f172a]/90 flex items-center gap-2">
                <Upload className="w-4 h-4" />
                Replace Resume
              </Button>
            </div>
            <div className="flex items-center gap-2 text-sm text-gray-600">
              <ChevronDown className="w-4 h-4" />
              <span>Expand All</span>
            </div>
          </div>
        </ProfileSection>

        {/* Personal Information */}
        <ProfileSection
          title="Personal Information"
          status="warning"
          isExpanded={expandedSections.personal}
          onToggle={() => toggleSection("personal")}
          showEdit={true}
          onEdit={() => handleEditSection("personal")}
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <div>
                <span className="font-bold text-black">First Name:</span>{" "}
                <span className={profileData.personal.firstName ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.firstName)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">Last Name:</span>{" "}
                <span className={profileData.personal.lastName ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.lastName)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">Gender:</span>{" "}
                <span className={profileData.personal.gender ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.gender)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">Email:</span>{" "}
                <span className={profileData.personal.email ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.email)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">Phone:</span>{" "}
                <span className={profileData.personal.phone ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.phone)}
                </span>
              </div>
            </div>
            <div className="space-y-4">
              <div>
                <span className="font-bold text-black">Address:</span>{" "}
                <span className={profileData.personal.address ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.address)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">City:</span>{" "}
                <span className={profileData.personal.city ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.city)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">State:</span>{" "}
                <span className={profileData.personal.state ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.state)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">Zip Code:</span>{" "}
                <span className={profileData.personal.zipCode ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.zipCode)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">Country:</span>{" "}
                <span className={profileData.personal.country ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.country)}
                </span>
              </div>
              <div>
                <span className="font-bold text-black">Citizenship:</span>{" "}
                <span className={profileData.personal.citizenship ? "text-black" : "text-gray-500 italic"}>
                  {formatValue(profileData.personal.citizenship)}
                </span>
              </div>
            </div>
          </div>
        </ProfileSection>

        {/* Job Preferences */}
        <ProfileSection
          title="Job Preferences"
          status="warning"
          isExpanded={expandedSections.jobPreferences}
          onToggle={() => toggleSection("jobPreferences")}
          showEdit={true}
          onEdit={() => handleEditSection("jobPreferences")}
        >
          <div className="space-y-3">
            <div>
              <span className="font-bold text-black">LinkedIn:</span>{" "}
              <span className={profileData.jobPreferences.linkedIn ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.linkedIn)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Twitter:</span>{" "}
              <span className={profileData.jobPreferences.twitter ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.twitter)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">GitHub:</span>{" "}
              <span className={profileData.jobPreferences.github ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.github)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Portfolio:</span>{" "}
              <span className={profileData.jobPreferences.portfolio ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.portfolio)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Other URL:</span>{" "}
              <span className={profileData.jobPreferences.otherUrl ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.otherUrl)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Current Salary:</span>{" "}
              <span className={profileData.jobPreferences.currentSalary ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.currentSalary)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Expected Salary:</span>{" "}
              <span className={profileData.jobPreferences.expectedSalary ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.expectedSalary)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Notice Period:</span>{" "}
              <span className={profileData.jobPreferences.noticePeriod ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.noticePeriod)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Total Experience:</span>{" "}
              <span className={profileData.jobPreferences.totalExperience ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.totalExperience)}
              </span>
            </div>
          </div>
        </ProfileSection>

        {/* Work Experience */}
        <ProfileSection
          title="Work Experience"
          status={hasWorkExperience ? "success" : "warning"}
          isExpanded={expandedSections.workExperience}
          onToggle={() => toggleSection("workExperience")}
          showEdit={true}
        >
          {hasWorkExperience ? (
            <div className="space-y-6 relative">
              <div className="absolute left-2 top-0 bottom-0 w-0.5 bg-gray-300"></div>
              {profileData.workExperience.map((exp, index) => (
                <div key={index} className="relative pl-8">
                  <div className="absolute left-1 top-2 w-3 h-3 bg-black rounded-full"></div>
                  <div className="mb-2">
                    <h4 className="font-bold text-black">{exp.role}</h4>
                    <p className="text-black">{exp.company} • {exp.location}</p>
                    {exp.duration && <p className="text-gray-600">{exp.duration}</p>}
                  </div>
                  {exp.description && (
                    <p className="text-sm text-gray-700">{exp.description}</p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No work experience added yet.</p>
          )}
        </ProfileSection>

        {/* Education */}
        <ProfileSection
          title="Education"
          status={hasEducation ? "success" : "warning"}
          isExpanded={expandedSections.education}
          onToggle={() => toggleSection("education")}
          showEdit={true}
        >
          {hasEducation ? (
            <div className="space-y-6 relative">
              <div className="absolute left-2 top-0 bottom-0 w-0.5 bg-gray-300"></div>
              {profileData.education.map((edu, index) => (
                <div key={index} className="relative pl-8">
                  <div className="absolute left-1 top-2 w-3 h-3 bg-black rounded-full"></div>
                  <div>
                    <h4 className="font-bold text-black">{edu.degree}</h4>
                    <p className="text-black">{edu.institution} • {edu.location}</p>
                    <p className="text-gray-600">
                      {edu.duration || "Duration not specified"}
                      {edu.gpa && ` • GPA: ${edu.gpa}`}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No education added yet.</p>
          )}
        </ProfileSection>

        {/* Skills */}
        <ProfileSection
          title="Skills"
          status={hasSkills ? "success" : "warning"}
          isExpanded={expandedSections.skills}
          onToggle={() => toggleSection("skills")}
          showEdit={true}
          onEdit={() => handleEditSection("skills")}
        >
          {hasSkills ? (
            <div className="flex flex-wrap gap-2">
              {profileData.skills.map((skill, index) => (
                <span
                  key={index}
                  className="px-3 py-1 bg-gray-200 text-black rounded-full text-sm"
                >
                  {skill}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No skills added yet.</p>
          )}
        </ProfileSection>

        {/* Languages */}
        <ProfileSection
          title="Languages"
          status={hasLanguages ? "success" : "none"}
          isExpanded={expandedSections.languages}
          onToggle={() => toggleSection("languages")}
          showEdit={true}
          onEdit={() => handleEditSection("languages")}
          showAdd={true}
        >
          {hasLanguages ? (
            <div className="space-y-2">
              {profileData.languages.map((lang, index) => (
                <div key={index} className="text-black">{lang}</div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No languages added yet.</p>
          )}
        </ProfileSection>

        {/* Achievements */}
        <ProfileSection
          title="Achievements"
          status={hasAchievements ? "success" : "none"}
          isExpanded={expandedSections.achievements}
          onToggle={() => toggleSection("achievements")}
          showEdit={true}
          onEdit={() => handleEditSection("achievements")}
          showAdd={true}
        >
          {hasAchievements ? (
            <div className="space-y-2">
              {profileData.achievements.map((achievement, index) => (
                <div key={index} className="text-black">{achievement}</div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No achievements added yet.</p>
          )}
        </ProfileSection>

        {/* Certifications */}
        <ProfileSection
          title="Certifications"
          status={hasCertifications ? "success" : "none"}
          isExpanded={expandedSections.certifications}
          onToggle={() => toggleSection("certifications")}
          showEdit={true}
          onEdit={() => handleEditSection("certifications")}
          showAdd={true}
        >
          {hasCertifications ? (
            <div className="space-y-2">
              {profileData.certifications.map((cert, index) => (
                <div key={index} className="text-black">{cert}</div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 italic">No certifications added yet.</p>
          )}
        </ProfileSection>

        {/* Additional Job Preferences */}
        <ProfileSection
          title="Additional Job Preferences"
          status="none"
          isExpanded={expandedSections.jobPreferences}
          onToggle={() => toggleSection("jobPreferences")}
          showEdit={false}
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <span className="font-bold text-black">Expected Joining Date:</span>{" "}
              <span className={profileData.jobPreferences.expectedJoiningDate ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.expectedJoiningDate)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Companies to Exclude:</span>{" "}
              <span className={profileData.jobPreferences.companiesToExclude ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.companiesToExclude)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Willing to Relocate:</span>{" "}
              <span className={profileData.jobPreferences.willingToRelocate ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.willingToRelocate)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Driving License:</span>{" "}
              <span className={profileData.jobPreferences.drivingLicense ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.drivingLicense)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Visa Requirement:</span>{" "}
              <span className={profileData.jobPreferences.visaRequirement ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.visaRequirement)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Authorized Work Countries:</span>{" "}
              <span className={profileData.jobPreferences.authorizedWorkCountries ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.authorizedWorkCountries)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Veteran Status:</span>{" "}
              <span className={profileData.jobPreferences.veteranStatus ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.veteranStatus)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Disability:</span>{" "}
              <span className={profileData.jobPreferences.disability ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.jobPreferences.disability)}
              </span>
            </div>
          </div>
        </ProfileSection>

        {/* Race/Ethnicity and Security Clearance */}
        <ProfileSection
          title="Additional Information"
          status="none"
          isExpanded={true}
          onToggle={() => {}}
          showEdit={false}
        >
          <div className="space-y-3">
            <div>
              <span className="font-bold text-black">Race/Ethnicity:</span>{" "}
              <span className={profileData.additional.raceEthnicity ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.additional.raceEthnicity)}
              </span>
            </div>
            <div>
              <span className="font-bold text-black">Security Clearance:</span>{" "}
              <span className={profileData.additional.securityClearance ? "text-black" : "text-gray-500 italic"}>
                {formatValueOrNotSpecified(profileData.additional.securityClearance)}
              </span>
            </div>
          </div>
        </ProfileSection>
      </main>

      {/* Edit Section Modal */}
      {editingSection && (
        <EditSectionModal
          isOpen={!!editingSection}
          onClose={() => setEditingSection(null)}
          title={editingSection === "personal" ? "Personal Information" :
                 editingSection === "jobPreferences" ? "Job Preferences" :
                 editingSection === "skills" ? "Skills" :
                 editingSection === "languages" ? "Languages" :
                 editingSection === "achievements" ? "Achievements" :
                 editingSection === "certifications" ? "Certifications" : ""}
          fields={getEditModalFields(editingSection)}
          initialData={getEditModalData(editingSection)}
          onSave={(data) => handleSaveSection(editingSection, data)}
        />
      )}
    </div>
  )
}
