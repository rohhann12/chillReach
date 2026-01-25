export interface ProfileData {
  name: string
  creationMethod: "upload" | "scratch"
  personal: {
    firstName: string
    lastName: string
    gender: string
    email: string
    phone: string
    address: string
    city: string
    state: string
    zipCode: string
    country: string
    citizenship: string
  }
  jobPreferences: {
    linkedIn: string
    twitter: string
    github: string
    portfolio: string
    otherUrl: string
    currentSalary: string
    expectedSalary: string
    noticePeriod: string
    totalExperience: string
    expectedJoiningDate: string
    companiesToExclude: string
    willingToRelocate: string
    drivingLicense: string
    visaRequirement: string
    authorizedWorkCountries: string
    veteranStatus: string
    disability: string
  }
  workExperience: Array<{
    role: string
    company: string
    location: string
    duration: string
    description: string
  }>
  education: Array<{
    degree: string
    institution: string
    location: string
    duration: string
    gpa: string
  }>
  skills: string[]
  languages: string[]
  achievements: string[]
  certifications: string[]
  additional: {
    raceEthnicity: string
    securityClearance: string
  }
}

export const getEmptyProfile = (name: string): ProfileData => ({
  name,
  creationMethod: "scratch",
  personal: {
    firstName: "",
    lastName: "",
    gender: "",
    email: "",
    phone: "",
    address: "",
    city: "",
    state: "",
    zipCode: "",
    country: "",
    citizenship: "",
  },
  jobPreferences: {
    linkedIn: "",
    twitter: "",
    github: "",
    portfolio: "",
    otherUrl: "",
    currentSalary: "",
    expectedSalary: "",
    noticePeriod: "",
    totalExperience: "",
    expectedJoiningDate: "",
    companiesToExclude: "",
    willingToRelocate: "",
    drivingLicense: "",
    visaRequirement: "",
    authorizedWorkCountries: "",
    veteranStatus: "",
    disability: "",
  },
  workExperience: [],
  education: [],
  skills: [],
  languages: [],
  achievements: [],
  certifications: [],
  additional: {
    raceEthnicity: "",
    securityClearance: "",
  },
})

export const getSampleProfile = (name: string): ProfileData => ({
  name,
  creationMethod: "upload",
  personal: {
    firstName: "Kartar",
    lastName: "Kohli",
    gender: "",
    email: "kkohli be22@thapar.edu",
    phone: "9667739668",
    address: "",
    city: "Delhi",
    state: "Delhi",
    zipCode: "",
    country: "India",
    citizenship: "",
  },
  jobPreferences: {
    linkedIn: "linkedin.com/in/kartar-singh-kohli",
    twitter: "",
    github: "",
    portfolio: "",
    otherUrl: "",
    currentSalary: "",
    expectedSalary: "",
    noticePeriod: "",
    totalExperience: "2 years",
    expectedJoiningDate: "",
    companiesToExclude: "",
    willingToRelocate: "",
    drivingLicense: "",
    visaRequirement: "",
    authorizedWorkCountries: "",
    veteranStatus: "",
    disability: "",
  },
  workExperience: [
    {
      role: "Managing Information Systems (MIS) Intern",
      company: "Ericsson Cable Industries",
      location: "Delhi, India",
      duration: "",
      description: "Assisted in developing real-time KPI tracking workflows in Google Sheets and Excel, contributing to improved data visibility and decision-making processes.",
    },
    {
      role: "Corporate Alliance Managing Intern",
      company: "Suns Reality Group",
      location: "Remote",
      duration: "",
      description: "Conducted in-depth market research and competitor analysis to support strategic business development initiatives.",
    },
  ],
  education: [
    {
      degree: "B.Tech",
      institution: "Thapar University",
      location: "Patiala, Punjab",
      duration: "",
      gpa: "7.6",
    },
    {
      degree: "Senior Secondary",
      institution: "Apeejay School",
      location: "Pitampura, Delhi",
      duration: "",
      gpa: "",
    },
  ],
  skills: [
    "Python • 1 year", "NumPy • 1 year", "Pandas • 1 year", "Django • 1 year",
    "Flask • 1 year", "Machine Learning • 1 year", "C/C++ • 1 year",
    "Embedded Systems • 1 year", "Data Structures • 1 year", "Algorithms • 1 year",
    "Operating Systems • 1 year", "Computer Architecture • 1 year", "SQL • 1 year",
    "Database Management • 1 year", "Data Analysis • 1 year", "PL/SQL • 1 year",
    "T-SQL • 1 year", "MySQL • 1 year", "JavaScript • 1 year", "React.js • 1 year",
    "Node.js • 1 year", "AngularJS • 1 year", "Vue.js • 1 year", "ES6 • 1 year",
    "CSS • 1 year", "HTML • 1 year", "Sass • 1 year", "Bootstrap • 1 year"
  ],
  languages: [],
  achievements: [],
  certifications: [],
  additional: {
    raceEthnicity: "",
    securityClearance: "",
  },
})
