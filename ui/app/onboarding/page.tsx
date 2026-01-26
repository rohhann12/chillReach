"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"

export default function OnboardingPage() {
  const router = useRouter()
  const [currentStep, setCurrentStep] = useState(1)
  const [name, setName] = useState("")
  const [jobTitle, setJobTitle] = useState("")
  const [country, setCountry] = useState("")
  const [jobType, setJobType] = useState("")
  const [experience, setExperience] = useState("")
  const [expectedSalary, setExpectedSalary] = useState("")
  const [currentSalary, setCurrentSalary] = useState("")

  const handleNext = () => {
    if (currentStep === 1 && !name.trim()) return
    if (currentStep === 3) {
      // Complete onboarding
      localStorage.setItem("onboardingComplete", "true")
      router.push("/")
      return
    }
    setCurrentStep(currentStep + 1)
  }

  const handleBack = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1)
    }
  }

  const renderProgressBar = () => {
    const totalSteps = 3
    return (
      <div className="flex gap-2 mb-8">
        {Array.from({ length: totalSteps }).map((_, index) => (
          <div
            key={index}
            className={`h-1 rounded-full transition-all ${index + 1 === currentStep
                ? "bg-[#6366f1] flex-1"
                : index + 1 < currentStep
                  ? "bg-[#6366f1] flex-1"
                  : "bg-gray-200 flex-1"
              }`}
          />
        ))}
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
      <div className="w-full max-w-2xl bg-white rounded-2xl shadow-xl p-8 md:p-12">
        {/* Logo */}
        <div className="mb-8">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-[#0f172a] rounded flex items-center justify-center">
              <div className="w-4 h-4 bg-white rounded"></div>
            </div>
            <span className="text-2xl font-bold text-[#0f172a]">GetYouJob</span>
          </div>
        </div>

        {renderProgressBar()}

        {/* Step 1: Name Input */}
        {currentStep === 1 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-3xl font-bold text-[#0f172a] mb-2">Hi there 👋</h2>
              <p className="text-xl text-gray-600">What should I call you?</p>
            </div>
            <div>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && name.trim()) {
                    handleNext()
                  }
                }}
                placeholder="Enter your name"
                className="w-full px-4 py-3 border-2 border-[#6366f1] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#6366f1] text-lg placeholder:text-black"
                autoFocus
              />
            </div>
            {name && (
              <p className="text-gray-600">
                Nice to meet you, {name}! 👋
              </p>
            )}
            <div className="flex justify-end">
              <button
                onClick={handleNext}
                disabled={!name.trim()}
                className="px-8 py-3 bg-[#0f172a] text-white rounded-lg hover:bg-[#0f172a]/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed font-medium"
              >
                Next
              </button>
            </div>
          </div>
        )}

        {/* Step 2: Who are you applying for? */}
        {currentStep === 2 && (
          <div className="space-y-6">
            <h2 className="text-3xl font-bold text-[#0f172a] mb-2">
              Hi {name}, so who are you applying for?
            </h2>
            <div className="space-y-3">
              <label className="flex items-center p-4 border-2 border-[#6366f1] rounded-lg cursor-pointer hover:bg-blue-50 transition-colors">
                <input
                  type="radio"
                  name="applyFor"
                  value="myself"
                  defaultChecked
                  className="w-5 h-5 text-[#6366f1] border-gray-300 focus:ring-[#6366f1]"
                />
                <span className="ml-3 text-lg font-medium text-gray-900">For Myself</span>
              </label>
            </div>
            <div className="flex justify-between">
              <button
                onClick={handleBack}
                className="px-8 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium"
              >
                Back
              </button>
              <button
                onClick={handleNext}
                className="px-8 py-3 bg-[#0f172a] text-white rounded-lg hover:bg-[#0f172a]/90 transition-colors font-medium"
              >
                Next
              </button>
            </div>
          </div>
        )}

        {/* Step 3: Career Goals Form */}
        {currentStep === 3 && (
          <div className="space-y-6">
            <h2 className="text-3xl font-bold text-[#0f172a] mb-2">
              Tell us about your career goals
            </h2>

            {/* Desired job title */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Desired job title
              </label>
              <input
                type="text"
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                placeholder="Enter your desired job title"
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#6366f1] placeholder:text-black"
              />
            </div>

            {/* Preferred country */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Preferred country
              </label>
              <select
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#6366f1]"
              >
                <option value="">Select your preferred country</option>
                <option value="US">United States</option>
                <option value="UK">United Kingdom</option>
                <option value="CA">Canada</option>
                <option value="AU">Australia</option>
                <option value="DE">Germany</option>
                <option value="FR">France</option>
                <option value="Remote">Remote</option>
              </select>
            </div>

            {/* Job Type */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Job Type
              </label>
              <div className="grid grid-cols-3 gap-3">
                {["Full Time", "Part Time", "Freelancing", "Internship", "C2C", "Contract"].map((type) => (
                  <button
                    key={type}
                    onClick={() => setJobType(type)}
                    className={`px-4 py-2 rounded-lg border transition-colors ${jobType === type
                        ? "border-[#6366f1] bg-[#6366f1] text-white"
                        : "border-gray-300 hover:border-[#6366f1] bg-white"
                      }`}
                  >
                    {type}
                  </button>
                ))}
              </div>
            </div>

            {/* Years of experience */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Years of experience
              </label>
              <div className="grid grid-cols-3 gap-3">
                {["0-1 years", "1-3 years", "3-5 years", "5-10 years", "10+ years"].map((exp) => (
                  <button
                    key={exp}
                    onClick={() => setExperience(exp)}
                    className={`px-4 py-2 rounded-lg border transition-colors ${experience === exp
                        ? "border-[#6366f1] bg-[#6366f1] text-white"
                        : "border-gray-300 hover:border-[#6366f1] bg-white"
                      }`}
                  >
                    {exp}
                  </button>
                ))}
              </div>
            </div>

            {/* Expected salary range */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Expected salary range
              </label>
              <div className="grid grid-cols-3 gap-3">
                {[
                  "Under $30,000",
                  "$30,000 - $50,000",
                  "$50,000 - $75,000",
                  "$75,000 - $100,000",
                  "$100,000 - $150,000",
                  "Over $150,000"
                ].map((salary) => (
                  <button
                    key={salary}
                    onClick={() => setExpectedSalary(salary)}
                    className={`px-4 py-2 rounded-lg border transition-colors text-sm ${expectedSalary === salary
                        ? "border-[#6366f1] bg-[#6366f1] text-white"
                        : "border-gray-300 hover:border-[#6366f1] bg-white"
                      }`}
                  >
                    {salary}
                  </button>
                ))}
              </div>
            </div>

            {/* Current salary range */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Current salary range
              </label>
              <div className="grid grid-cols-3 gap-3">
                {[
                  "Under $30,000",
                  "$30,000 - $50,000",
                  "$50,000 - $75,000",
                  "$75,000 - $100,000",
                  "$100,000 - $150,000",
                  "Over $150,000"
                ].map((salary) => (
                  <button
                    key={salary}
                    onClick={() => setCurrentSalary(salary)}
                    className={`px-4 py-2 rounded-lg border transition-colors text-sm ${currentSalary === salary
                        ? "border-[#6366f1] bg-[#6366f1] text-white"
                        : "border-gray-300 hover:border-[#6366f1] bg-white"
                      }`}
                  >
                    {salary}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex justify-between pt-4">
              <button
                onClick={handleBack}
                className="px-8 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium"
              >
                Back
              </button>
              <button
                onClick={handleNext}
                className="px-8 py-3 bg-[#0f172a] text-white rounded-lg hover:bg-[#0f172a]/90 transition-colors font-medium"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
