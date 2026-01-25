"use client"

import { useState, useMemo } from "react"
import { useRouter } from "next/navigation"
import { ArrowLeft, Lock, Download, Upload, Edit, ChevronUp, ChevronDown, Check, AlertCircle, Plus } from "lucide-react"
import { Button } from "@/components/ui/button"
import { ProfileSection } from "./ProfileSection"
import { ProfileData } from "@/types/profile"
import { calculateProfileCompletion } from "@/utils/profileCompletion"

interface ProfileViewProps {
  profileData: ProfileData
  onBack: () => void
}

const formatValue = (value: string): string => {
  return value.trim() || "-"
}

const formatValueOrNotSpecified = (value: string): string => {
  return value.trim() || "Not specified"
}

export function ProfileView({ profileData, onBack }: ProfileViewProps) {
  const router = useRouter()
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

  const toggleSection = (section: string) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }))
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
          <Button className="bg-[#0f172a] text-white hover:bg-[#0f172a]/90 rounded-md px-4 py-2 flex items-center gap-2">
            <Lock className="w-4 h-4" />
            Explore Plans
          </Button>
        </div>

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
    </div>
  )
}
