import { ProfileData } from "@/types/profile"

export function calculateProfileCompletion(profile: ProfileData): number {
  const fields: Array<{ value: any; weight: number }> = [
    // Personal Information (weight: 20%)
    { value: profile.personal.firstName, weight: 2 },
    { value: profile.personal.lastName, weight: 2 },
    { value: profile.personal.email, weight: 2 },
    { value: profile.personal.phone, weight: 2 },
    { value: profile.personal.gender, weight: 1 },
    { value: profile.personal.address, weight: 1 },
    { value: profile.personal.city, weight: 1.5 },
    { value: profile.personal.state, weight: 1.5 },
    { value: profile.personal.zipCode, weight: 1 },
    { value: profile.personal.country, weight: 2 },
    { value: profile.personal.citizenship, weight: 1.5 },
    
    // Job Preferences (weight: 15%)
    { value: profile.jobPreferences.linkedIn, weight: 2 },
    { value: profile.jobPreferences.github, weight: 1.5 },
    { value: profile.jobPreferences.portfolio, weight: 1.5 },
    { value: profile.jobPreferences.totalExperience, weight: 2.5 },
    { value: profile.jobPreferences.currentSalary, weight: 1 },
    { value: profile.jobPreferences.expectedSalary, weight: 1 },
    { value: profile.jobPreferences.noticePeriod, weight: 1 },
    { value: profile.jobPreferences.twitter, weight: 0.5 },
    { value: profile.jobPreferences.otherUrl, weight: 0.5 },
    { value: profile.jobPreferences.willingToRelocate, weight: 1.5 },
    { value: profile.jobPreferences.visaRequirement, weight: 1 },
    { value: profile.jobPreferences.authorizedWorkCountries, weight: 1 },
    
    // Work Experience (weight: 20%)
    { value: profile.workExperience.length > 0, weight: 20 },
    
    // Education (weight: 15%)
    { value: profile.education.length > 0, weight: 15 },
    
    // Skills (weight: 15%)
    { value: profile.skills.length > 0, weight: 15 },
    
    // Languages, Achievements, Certifications (weight: 10%)
    { value: profile.languages.length > 0, weight: 3 },
    { value: profile.achievements.length > 0, weight: 3 },
    { value: profile.certifications.length > 0, weight: 4 },
    
    // Additional (weight: 5%)
    { value: profile.additional.raceEthnicity, weight: 2.5 },
    { value: profile.additional.securityClearance, weight: 2.5 },
  ]

  let completedWeight = 0
  let totalWeight = 0

  fields.forEach(field => {
    const isFilled = typeof field.value === "boolean" 
      ? field.value 
      : (typeof field.value === "string" ? field.value.trim() !== "" : field.value !== null && field.value !== undefined)
    
    if (isFilled) {
      completedWeight += field.weight
    }
    totalWeight += field.weight
  })

  return Math.round((completedWeight / totalWeight) * 100)
}
