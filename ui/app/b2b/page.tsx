"use client"

import { useState } from "react"
import { Building2, Users, Briefcase, Mail, Phone, Globe, ChevronRight, Check, ArrowLeft } from "lucide-react"
import Link from "next/link"

interface FormData {
  companyName: string
  industry: string
  companySize: string
  contactName: string
  email: string
  phone: string
  website: string
  hiringVolume: string
  currentChallenges: string[]
  interestedFeatures: string[]
  timeline: string
  budget: string
  additionalNotes: string
}

const industries = [
  "Technology", "Finance & Banking", "Healthcare", "Manufacturing",
  "Retail & E-commerce", "Consulting", "Media & Entertainment",
  "Real Estate", "Education", "Other"
]

const companySizes = [
  "1-10 employees", "11-50 employees", "51-200 employees",
  "201-500 employees", "501-1000 employees", "1000+ employees"
]

const hiringVolumes = [
  "1-10 hires/month", "11-50 hires/month", "51-100 hires/month", "100+ hires/month"
]

const challenges = [
  "High volume of applications to process",
  "Slow time-to-hire",
  "Poor candidate experience",
  "Manual screening is time-consuming",
  "Difficulty finding qualified candidates",
  "High cost per hire",
  "Inconsistent hiring process",
  "Lack of analytics and insights"
]

const features = [
  "Automated application processing",
  "AI-powered candidate screening",
  "Bulk job posting",
  "Custom careers page",
  "API integration with existing ATS",
  "White-label solution",
  "Dedicated account manager",
  "Custom reporting & analytics"
]

const timelines = [
  "Immediate (within 1 week)",
  "Short-term (1-4 weeks)",
  "Medium-term (1-3 months)",
  "Long-term (3+ months)",
  "Just exploring"
]

export default function B2BOnboardingPage() {
  const [step, setStep] = useState(1)
  const [formData, setFormData] = useState<FormData>({
    companyName: "",
    industry: "",
    companySize: "",
    contactName: "",
    email: "",
    phone: "",
    website: "",
    hiringVolume: "",
    currentChallenges: [],
    interestedFeatures: [],
    timeline: "",
    budget: "",
    additionalNotes: ""
  })
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isSubmitted, setIsSubmitted] = useState(false)

  const updateField = (field: keyof FormData, value: string | string[]) => {
    setFormData(prev => ({ ...prev, [field]: value }))
  }

  const toggleArrayItem = (field: "currentChallenges" | "interestedFeatures", item: string) => {
    setFormData(prev => ({
      ...prev,
      [field]: prev[field].includes(item)
        ? prev[field].filter(i => i !== item)
        : [...prev[field], item]
    }))
  }

  const handleSubmit = async () => {
    setIsSubmitting(true)
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 1500))
    setIsSubmitting(false)
    setIsSubmitted(true)
  }

  const totalSteps = 4
  const progress = (step / totalSteps) * 100

  if (isSubmitted) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center p-4">
        <div className="bg-white rounded-3xl p-12 max-w-lg text-center shadow-2xl">
          <div className="w-20 h-20 bg-[#c5f82a] rounded-full flex items-center justify-center mx-auto mb-6">
            <Check className="w-10 h-10 text-black" />
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-4">Thank You!</h1>
          <p className="text-gray-600 mb-8">
            We&apos;ve received your inquiry. Our enterprise team will reach out within 24 hours
            to discuss how ChillReach can transform your hiring process.
          </p>
          <Link
            href="/"
            className="inline-flex items-center gap-2 px-6 py-3 bg-gray-900 text-white rounded-full font-medium hover:bg-gray-800 transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Home
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900">
      {/* Header */}
      <header className="border-b border-gray-700/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2">
            <div className="w-8 h-8 bg-[#c5f82a] rounded-lg flex items-center justify-center">
              <span className="text-black font-bold text-sm">CR</span>
            </div>
            <span className="text-xl font-bold text-white">ChillReach</span>
            <span className="text-sm text-gray-400 ml-2">for Enterprise</span>
          </Link>
          <Link href="/" className="text-gray-400 hover:text-white transition-colors text-sm">
            Back to Home
          </Link>
        </div>
      </header>

      <div className="max-w-4xl mx-auto px-4 py-12">
        {/* Progress Bar */}
        <div className="mb-12">
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm text-gray-400">Step {step} of {totalSteps}</span>
            <span className="text-sm text-[#c5f82a]">{Math.round(progress)}% complete</span>
          </div>
          <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-[#c5f82a] transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {/* Step 1: Company Info */}
        {step === 1 && (
          <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl p-8 border border-gray-700/50">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-12 h-12 bg-[#c5f82a]/20 rounded-xl flex items-center justify-center">
                <Building2 className="w-6 h-6 text-[#c5f82a]" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-white">Company Information</h2>
                <p className="text-gray-400">Tell us about your organization</p>
              </div>
            </div>

            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Company Name *</label>
                <input
                  type="text"
                  value={formData.companyName}
                  onChange={(e) => updateField("companyName", e.target.value)}
                  className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:border-[#c5f82a] transition-colors"
                  placeholder="Enter your company name"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Industry *</label>
                <select
                  value={formData.industry}
                  onChange={(e) => updateField("industry", e.target.value)}
                  className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600 rounded-xl text-white focus:outline-none focus:border-[#c5f82a] transition-colors"
                >
                  <option value="">Select your industry</option>
                  {industries.map(ind => (
                    <option key={ind} value={ind}>{ind}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Company Size *</label>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                  {companySizes.map(size => (
                    <button
                      key={size}
                      type="button"
                      onClick={() => updateField("companySize", size)}
                      className={`px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                        formData.companySize === size
                          ? "bg-[#c5f82a] text-black"
                          : "bg-gray-700/50 text-gray-300 hover:bg-gray-600/50 border border-gray-600"
                      }`}
                    >
                      {size}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Company Website</label>
                <div className="relative">
                  <Globe className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type="url"
                    value={formData.website}
                    onChange={(e) => updateField("website", e.target.value)}
                    className="w-full pl-12 pr-4 py-3 bg-gray-700/50 border border-gray-600 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:border-[#c5f82a] transition-colors"
                    placeholder="https://yourcompany.com"
                  />
                </div>
              </div>
            </div>

            <div className="flex justify-end mt-8">
              <button
                onClick={() => setStep(2)}
                disabled={!formData.companyName || !formData.industry || !formData.companySize}
                className="flex items-center gap-2 px-6 py-3 bg-[#c5f82a] text-black rounded-full font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Continue
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* Step 2: Contact Info */}
        {step === 2 && (
          <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl p-8 border border-gray-700/50">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-12 h-12 bg-[#c5f82a]/20 rounded-xl flex items-center justify-center">
                <Users className="w-6 h-6 text-[#c5f82a]" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-white">Contact Details</h2>
                <p className="text-gray-400">How can we reach you?</p>
              </div>
            </div>

            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Your Name *</label>
                <input
                  type="text"
                  value={formData.contactName}
                  onChange={(e) => updateField("contactName", e.target.value)}
                  className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:border-[#c5f82a] transition-colors"
                  placeholder="Enter your full name"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Work Email *</label>
                <div className="relative">
                  <Mail className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type="email"
                    value={formData.email}
                    onChange={(e) => updateField("email", e.target.value)}
                    className="w-full pl-12 pr-4 py-3 bg-gray-700/50 border border-gray-600 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:border-[#c5f82a] transition-colors"
                    placeholder="you@company.com"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Phone Number</label>
                <div className="relative">
                  <Phone className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type="tel"
                    value={formData.phone}
                    onChange={(e) => updateField("phone", e.target.value)}
                    className="w-full pl-12 pr-4 py-3 bg-gray-700/50 border border-gray-600 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:border-[#c5f82a] transition-colors"
                    placeholder="+1 (555) 000-0000"
                  />
                </div>
              </div>
            </div>

            <div className="flex justify-between mt-8">
              <button
                onClick={() => setStep(1)}
                className="px-6 py-3 text-gray-400 hover:text-white transition-colors"
              >
                Back
              </button>
              <button
                onClick={() => setStep(3)}
                disabled={!formData.contactName || !formData.email}
                className="flex items-center gap-2 px-6 py-3 bg-[#c5f82a] text-black rounded-full font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Continue
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* Step 3: Hiring Needs */}
        {step === 3 && (
          <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl p-8 border border-gray-700/50">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-12 h-12 bg-[#c5f82a]/20 rounded-xl flex items-center justify-center">
                <Briefcase className="w-6 h-6 text-[#c5f82a]" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-white">Hiring Needs</h2>
                <p className="text-gray-400">Help us understand your requirements</p>
              </div>
            </div>

            <div className="space-y-8">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-3">Monthly Hiring Volume *</label>
                <div className="grid grid-cols-2 gap-3">
                  {hiringVolumes.map(vol => (
                    <button
                      key={vol}
                      type="button"
                      onClick={() => updateField("hiringVolume", vol)}
                      className={`px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                        formData.hiringVolume === vol
                          ? "bg-[#c5f82a] text-black"
                          : "bg-gray-700/50 text-gray-300 hover:bg-gray-600/50 border border-gray-600"
                      }`}
                    >
                      {vol}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-3">Current Challenges (Select all that apply)</label>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {challenges.map(challenge => (
                    <button
                      key={challenge}
                      type="button"
                      onClick={() => toggleArrayItem("currentChallenges", challenge)}
                      className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm text-left transition-all ${
                        formData.currentChallenges.includes(challenge)
                          ? "bg-[#c5f82a]/20 text-[#c5f82a] border border-[#c5f82a]"
                          : "bg-gray-700/50 text-gray-300 hover:bg-gray-600/50 border border-gray-600"
                      }`}
                    >
                      <div className={`w-5 h-5 rounded-md border-2 flex items-center justify-center flex-shrink-0 ${
                        formData.currentChallenges.includes(challenge)
                          ? "border-[#c5f82a] bg-[#c5f82a]"
                          : "border-gray-500"
                      }`}>
                        {formData.currentChallenges.includes(challenge) && (
                          <Check className="w-3 h-3 text-black" />
                        )}
                      </div>
                      {challenge}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex justify-between mt-8">
              <button
                onClick={() => setStep(2)}
                className="px-6 py-3 text-gray-400 hover:text-white transition-colors"
              >
                Back
              </button>
              <button
                onClick={() => setStep(4)}
                disabled={!formData.hiringVolume}
                className="flex items-center gap-2 px-6 py-3 bg-[#c5f82a] text-black rounded-full font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Continue
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* Step 4: Preferences & Submit */}
        {step === 4 && (
          <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl p-8 border border-gray-700/50">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-12 h-12 bg-[#c5f82a]/20 rounded-xl flex items-center justify-center">
                <Check className="w-6 h-6 text-[#c5f82a]" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-white">Almost Done!</h2>
                <p className="text-gray-400">A few more details to personalize your experience</p>
              </div>
            </div>

            <div className="space-y-8">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-3">Interested Features</label>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {features.map(feature => (
                    <button
                      key={feature}
                      type="button"
                      onClick={() => toggleArrayItem("interestedFeatures", feature)}
                      className={`flex items-center gap-3 px-4 py-3 rounded-xl text-sm text-left transition-all ${
                        formData.interestedFeatures.includes(feature)
                          ? "bg-[#c5f82a]/20 text-[#c5f82a] border border-[#c5f82a]"
                          : "bg-gray-700/50 text-gray-300 hover:bg-gray-600/50 border border-gray-600"
                      }`}
                    >
                      <div className={`w-5 h-5 rounded-md border-2 flex items-center justify-center flex-shrink-0 ${
                        formData.interestedFeatures.includes(feature)
                          ? "border-[#c5f82a] bg-[#c5f82a]"
                          : "border-gray-500"
                      }`}>
                        {formData.interestedFeatures.includes(feature) && (
                          <Check className="w-3 h-3 text-black" />
                        )}
                      </div>
                      {feature}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-3">Implementation Timeline *</label>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {timelines.map(time => (
                    <button
                      key={time}
                      type="button"
                      onClick={() => updateField("timeline", time)}
                      className={`px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                        formData.timeline === time
                          ? "bg-[#c5f82a] text-black"
                          : "bg-gray-700/50 text-gray-300 hover:bg-gray-600/50 border border-gray-600"
                      }`}
                    >
                      {time}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Additional Notes</label>
                <textarea
                  value={formData.additionalNotes}
                  onChange={(e) => updateField("additionalNotes", e.target.value)}
                  rows={4}
                  className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:border-[#c5f82a] transition-colors resize-none"
                  placeholder="Tell us anything else that might help us understand your needs..."
                />
              </div>
            </div>

            <div className="flex justify-between mt-8">
              <button
                onClick={() => setStep(3)}
                className="px-6 py-3 text-gray-400 hover:text-white transition-colors"
              >
                Back
              </button>
              <button
                onClick={handleSubmit}
                disabled={!formData.timeline || isSubmitting}
                className="flex items-center gap-2 px-8 py-3 bg-[#c5f82a] text-black rounded-full font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isSubmitting ? (
                  <>
                    <div className="w-4 h-4 border-2 border-black/30 border-t-black rounded-full animate-spin" />
                    Submitting...
                  </>
                ) : (
                  <>
                    Submit Request
                    <ChevronRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        {/* Trust indicators */}
        <div className="mt-12 text-center">
          <p className="text-gray-500 text-sm mb-4">Trusted by leading companies worldwide</p>
          <div className="flex items-center justify-center gap-8 opacity-50">
            <div className="text-gray-400 font-bold text-lg">TechCorp</div>
            <div className="text-gray-400 font-bold text-lg">FinanceHub</div>
            <div className="text-gray-400 font-bold text-lg">HealthPlus</div>
            <div className="text-gray-400 font-bold text-lg">RetailMax</div>
          </div>
        </div>
      </div>
    </div>
  )
}
