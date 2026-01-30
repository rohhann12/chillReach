"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { Mail, Send, ChevronDown, Check, Loader2, ExternalLink } from "lucide-react"
import { useState, useEffect } from "react"
import { toast } from "sonner"
import {
  getFounders,
  getColdTemplates,
  sendColdEmailsToFounders,
  getColdEmailStats,
  Founder,
  ColdEmailTemplate
} from "@/lib/api"

export default function ColdEmailsPage() {
  const [founders, setFounders] = useState<Founder[]>([])
  const [templates, setTemplates] = useState<ColdEmailTemplate[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedFounders, setSelectedFounders] = useState<Set<number>>(new Set())
  const [templateSelections, setTemplateSelections] = useState<Record<number, number>>({})
  const [emailsSent, setEmailsSent] = useState(0)
  const [openDropdown, setOpenDropdown] = useState<number | null>(null)
  const [sending, setSending] = useState(false)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      setLoading(true)
      const [foundersData, templatesData, stats] = await Promise.all([
        getFounders(),
        getColdTemplates(),
        getColdEmailStats()
      ])
      setFounders(foundersData)
      setTemplates(templatesData)
      setEmailsSent(stats.emails_sent)
    } catch (error) {
      console.error("Failed to fetch data:", error)
      toast.error("Failed to load data")
    } finally {
      setLoading(false)
    }
  }

  const toggleFounder = (id: number) => {
    const newSelected = new Set(selectedFounders)
    if (newSelected.has(id)) {
      newSelected.delete(id)
    } else {
      newSelected.add(id)
    }
    setSelectedFounders(newSelected)
  }

  const toggleAll = () => {
    if (selectedFounders.size === founders.length) {
      setSelectedFounders(new Set())
    } else {
      setSelectedFounders(new Set(founders.map(f => f.id)))
    }
  }

  const selectTemplate = (founderId: number, templateId: number) => {
    setTemplateSelections(prev => ({ ...prev, [founderId]: templateId }))
    setOpenDropdown(null)
  }

  const handleSendEmails = async () => {
    const selectedWithTemplates = Array.from(selectedFounders).filter(
      id => templateSelections[id]
    )

    if (selectedWithTemplates.length === 0) {
      toast.error("Please select founders and assign templates")
      return
    }

    // Group by template
    const byTemplate: Record<number, number[]> = {}
    selectedWithTemplates.forEach(founderId => {
      const templateId = templateSelections[founderId]
      if (!byTemplate[templateId]) {
        byTemplate[templateId] = []
      }
      byTemplate[templateId].push(founderId)
    })

    setSending(true)
    try {
      let totalSent = 0
      for (const [templateId, founderIds] of Object.entries(byTemplate)) {
        const result = await sendColdEmailsToFounders(founderIds, parseInt(templateId))
        totalSent += result.sent_count
      }
      toast.success(`Sent ${totalSent} email(s)`)
      setEmailsSent(prev => prev + totalSent)
      setSelectedFounders(new Set())
      setTemplateSelections({})
    } catch (error) {
      console.error("Failed to send emails:", error)
      toast.error("Failed to send emails")
    } finally {
      setSending(false)
    }
  }

  const getTemplateName = (templateId: number) => {
    return templates.find(t => t.id === templateId)?.name || ""
  }

  return (
    <AppLayout>
      <div className="max-w-6xl">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-600 flex items-center justify-center">
              <Mail className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Cold Emails</h1>
              <p className="text-gray-500">Send personalized outreach to startup founders</p>
            </div>
          </div>
        </div>

        {/* Stats Card */}
        <div className="bg-white rounded-xl border border-gray-200 p-6 mb-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500 mb-1">Number of Emails Sent</p>
              <p className="text-3xl font-bold text-gray-900">{emailsSent}</p>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-500 mb-1">Available Founders</p>
              <p className="text-3xl font-bold text-gray-900">{founders.length}</p>
            </div>
          </div>
        </div>

        {/* Loading State */}
        {loading ? (
          <div className="flex items-center justify-center py-20 bg-white rounded-xl border border-gray-200">
            <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
          </div>
        ) : templates.length === 0 ? (
          <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
            <Mail className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No templates yet</h3>
            <p className="text-gray-500 mb-4">Create email templates first before sending cold emails</p>
            <a
              href="/cold-templates"
              className="inline-flex items-center gap-2 px-4 py-2 bg-[#c5f82a] text-black rounded-lg font-medium hover:bg-[#b5e825] transition-colors"
            >
              Create Templates
            </a>
          </div>
        ) : founders.length === 0 ? (
          <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
            <Mail className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No founders available</h3>
            <p className="text-gray-500">Founder data will be loaded soon</p>
          </div>
        ) : (
          /* Founders Table */
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-100">
                    <th className="text-left py-4 px-4 w-12">
                      <input
                        type="checkbox"
                        checked={selectedFounders.size === founders.length && founders.length > 0}
                        onChange={toggleAll}
                        className="w-5 h-5 rounded border-gray-300 text-[#c5f82a] focus:ring-[#c5f82a] cursor-pointer"
                      />
                    </th>
                    <th className="text-left py-4 px-4 text-sm font-medium text-gray-500">Name</th>
                    <th className="text-left py-4 px-4 text-sm font-medium text-gray-500">Company</th>
                    <th className="text-left py-4 px-4 text-sm font-medium text-gray-500">Sector</th>
                    <th className="text-left py-4 px-4 text-sm font-medium text-gray-500">Email</th>
                    <th className="text-left py-4 px-4 text-sm font-medium text-gray-500">Template</th>
                    <th className="w-12"></th>
                  </tr>
                </thead>
                <tbody>
                  {founders.map(founder => (
                    <tr
                      key={founder.id}
                      className={`border-b border-gray-50 transition-colors ${
                        selectedFounders.has(founder.id) ? "bg-gray-50" : "hover:bg-gray-50"
                      }`}
                    >
                      <td className="py-4 px-4">
                        <input
                          type="checkbox"
                          checked={selectedFounders.has(founder.id)}
                          onChange={() => toggleFounder(founder.id)}
                          className="w-5 h-5 rounded border-gray-300 text-[#c5f82a] focus:ring-[#c5f82a] cursor-pointer"
                        />
                      </td>
                      <td className="py-4 px-4">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-gray-900">{founder.name}</span>
                          {founder.linkedin_url && (
                            <a
                              href={founder.linkedin_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-blue-500 hover:text-blue-600"
                              onClick={e => e.stopPropagation()}
                            >
                              <ExternalLink className="w-3.5 h-3.5" />
                            </a>
                          )}
                        </div>
                      </td>
                      <td className="py-4 px-4 text-gray-700">{founder.company || "-"}</td>
                      <td className="py-4 px-4">
                        {founder.sector ? (
                          <span className="px-2 py-1 bg-gray-100 rounded-full text-xs font-medium text-gray-600">
                            {founder.sector}
                          </span>
                        ) : (
                          "-"
                        )}
                      </td>
                      <td className="py-4 px-4 text-gray-600">{founder.email}</td>
                      <td className="py-4 px-4">
                        <div className="relative">
                          <button
                            onClick={() => setOpenDropdown(openDropdown === founder.id ? null : founder.id)}
                            className="flex items-center justify-between gap-2 w-44 px-3 py-2 border border-gray-200 rounded-lg text-sm hover:bg-gray-50 transition-colors"
                          >
                            <span className={templateSelections[founder.id] ? "text-gray-900" : "text-gray-400"}>
                              {templateSelections[founder.id]
                                ? getTemplateName(templateSelections[founder.id])
                                : "Choose Template"
                              }
                            </span>
                            <ChevronDown className="w-4 h-4 text-gray-400" />
                          </button>

                          {openDropdown === founder.id && (
                            <div className="absolute top-full left-0 mt-1 w-44 bg-white rounded-lg shadow-lg border border-gray-200 py-1 z-10">
                              {templates.map(template => (
                                <button
                                  key={template.id}
                                  onClick={() => selectTemplate(founder.id, template.id)}
                                  className="w-full px-3 py-2 text-left text-sm hover:bg-gray-50 flex items-center justify-between"
                                >
                                  <span className="text-gray-700">{template.name}</span>
                                  {templateSelections[founder.id] === template.id && (
                                    <Check className="w-4 h-4 text-green-500" />
                                  )}
                                </button>
                              ))}
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="py-4 px-4">
                        {founder.funding_stage && (
                          <span className="px-2 py-1 bg-green-50 text-green-700 rounded-full text-xs font-medium">
                            {founder.funding_stage}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Action Bar */}
            <div className="flex items-center justify-center p-4 border-t border-gray-100">
              <button
                onClick={handleSendEmails}
                disabled={selectedFounders.size === 0 || sending}
                className="flex items-center gap-2 px-6 py-3 bg-[#0f172a] text-white rounded-lg font-medium hover:bg-[#1e293b] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {sending ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
                Send Email{selectedFounders.size > 1 ? "s" : ""}
                {selectedFounders.size > 0 && ` (${selectedFounders.size})`}
              </button>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  )
}
