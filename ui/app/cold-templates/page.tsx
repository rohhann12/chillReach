"use client"

import { AppLayout } from "@/components/app/AppLayout"
import { Plus, Edit2, Trash2, X, Loader2 } from "lucide-react"
import { useState, useEffect } from "react"
import { toast } from "sonner"
import {
  getColdTemplates,
  createColdTemplate,
  updateColdTemplate,
  deleteColdTemplate,
  ColdEmailTemplate
} from "@/lib/api"

const PREDEFINED_TEMPLATES = {
  tech: [
    {
      name: "Tech: Quick Intro",
      subject: "Quick intro from [Your Name] - [Your Role]",
      body: "Hi [Recipient Name],\n\nI recently came across your profile and noticed your work with [Company/Project]. I'm [Your Role] at [Your Company] and I believe there could be some great synergies between what we're building and your expertise.\n\nWould you be open to a quick 15-min call next week to explore potential collaboration opportunities?\n\nLooking forward to hearing from you!\n\nBest regards,\n[Your Name]\n[Your Title]\n[Your Company]\n[Contact Info]"
    },
    {
      name: "Tech: Specific Project",
      subject: "Excited about [Project Name] - Collaboration opportunity",
      body: "Hi [Recipient Name],\n\nI've been following [Project/Company] and I'm genuinely impressed with your approach to [specific technical achievement].\n\nAt [Your Company], we're working on similar challenges in [your domain], and I think a conversation between our teams could be mutually beneficial.\n\nWould you have time for a quick chat?\n\nBest regards,\n[Your Name]\n[Your Title]\n[Your Company]"
    }
  ],
  nontech: [
    {
      name: "Non-Tech: Relationship Building",
      subject: "[Your Name] - Connection from [Company]",
      body: "Hi [Recipient Name],\n\nI came across your profile and was impressed by your background in [their field/expertise].\n\nAt [Your Company], we're expanding our [department/team] and I think your experience would be incredibly valuable to our mission.\n\nWould you be open to a coffee chat or quick call to discuss potential opportunities?\n\nLooking forward to connecting!\n\nBest regards,\n[Your Name]\n[Your Title]\n[Your Company]\n[Contact Info]"
    },
    {
      name: "Non-Tech: Value Proposition",
      subject: "Opportunity at [Company] for [Role]",
      body: "Hi [Recipient Name],\n\nI'm reaching out because your experience in [their domain] aligns perfectly with what we're building at [Your Company].\n\nWe're looking for talented individuals who understand the nuances of [industry/market], and based on your background, I think you'd be a great fit.\n\nWould you be interested in learning more about what we're doing?\n\nBest regards,\n[Your Name]\n[Your Title]\n[Your Company]"
    }
  ]
}

export default function ColdTemplatesPage() {
  const [templates, setTemplates] = useState<ColdEmailTemplate[]>([])
  const [loading, setLoading] = useState(true)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingTemplate, setEditingTemplate] = useState<ColdEmailTemplate | null>(null)
  const [saving, setSaving] = useState(false)
  const [formData, setFormData] = useState({
    name: "",
    subject: "",
    body: ""
  })

  const useTemplate = (template: { name: string; subject: string; body: string }) => {
    setFormData(template)
    setEditingTemplate(null)
    setIsModalOpen(true)
  }

  useEffect(() => {
    fetchTemplates()
  }, [])

  const fetchTemplates = async () => {
    try {
      setLoading(true)
      const data = await getColdTemplates()
      setTemplates(data)
    } catch (error) {
      console.error("Failed to fetch templates:", error)
      toast.error("Failed to load templates")
    } finally {
      setLoading(false)
    }
  }

  const openCreateModal = () => {
    setEditingTemplate(null)
    setFormData({ name: "", subject: "", body: "" })
    setIsModalOpen(true)
  }

  const openEditModal = (template: ColdEmailTemplate) => {
    setEditingTemplate(template)
    setFormData({
      name: template.name,
      subject: template.subject,
      body: template.body
    })
    setIsModalOpen(true)
  }

  const handleSubmit = async () => {
    if (!formData.name || !formData.subject || !formData.body) {
      toast.error("Please fill in all fields")
      return
    }

    setSaving(true)
    try {
      if (editingTemplate) {
        const updated = await updateColdTemplate(editingTemplate.id, formData)
        setTemplates(templates.map(t => t.id === editingTemplate.id ? updated : t))
        toast.success("Template updated")
      } else {
        const created = await createColdTemplate(formData)
        setTemplates([created, ...templates])
        toast.success("Template created")
      }
      setIsModalOpen(false)
    } catch (error) {
      console.error("Failed to save template:", error)
      toast.error("Failed to save template")
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await deleteColdTemplate(id)
      setTemplates(templates.filter(t => t.id !== id))
      toast.success("Template deleted")
    } catch (error) {
      console.error("Failed to delete template:", error)
      toast.error("Failed to delete template")
    }
  }

  return (
    <AppLayout>
      <div className="max-w-5xl">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Cold Email Templates</h1>
              <p className="text-gray-500">Create and manage your outreach templates</p>
            </div>
          </div>
        </div>

        {/* Loading State */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
          </div>
        ) : (
          <div className="space-y-8">
            {/* User Custom Templates */}
            <div>
              <h2 className="text-lg font-bold text-gray-900 mb-4">Your Custom Templates</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {/* Add New Card */}
                <button
                  onClick={openCreateModal}
                  className="bg-white rounded-xl border-2 border-dashed border-gray-200 p-6 hover:border-gray-300 hover:bg-gray-50 transition-all flex flex-col items-center justify-center min-h-[200px] group"
                >
                  <div className="w-12 h-12 rounded-full bg-gray-100 flex items-center justify-center mb-3 group-hover:bg-gray-200 transition-colors">
                    <Plus className="w-6 h-6 text-gray-500" />
                  </div>
                  <span className="font-medium text-gray-700">Add New Template</span>
                </button>

                {/* Template Cards */}
                {templates.map(template => (
                  <div
                    key={template.id}
                    className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-md transition-all"
                  >
                    <div className="flex items-start justify-between mb-3">
                      <h3 className="font-semibold text-gray-900">{template.name}</h3>
                      <div className="flex gap-1">
                        <button
                          onClick={() => openEditModal(template)}
                          className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-500 transition-colors"
                        >
                          <Edit2 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDelete(template.id)}
                          className="p-1.5 rounded-lg hover:bg-red-50 text-gray-500 hover:text-red-500 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                    <p className="text-sm text-gray-500 mb-3 font-mono bg-gray-50 px-2 py-1 rounded truncate">
                      {template.subject}
                    </p>
                    <p className="text-sm text-gray-600 line-clamp-3">
                      {template.body}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            {/* Predefined Templates */}
            <div>
              <h2 className="text-lg font-bold text-gray-900 mb-4">Tech Role Templates</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {PREDEFINED_TEMPLATES.tech.map((template, idx) => (
                  <div
                    key={idx}
                    className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-md transition-all"
                  >
                    <div className="flex items-start justify-between mb-3">
                      <h3 className="font-semibold text-gray-900">{template.name}</h3>
                    </div>
                    <p className="text-sm text-gray-500 mb-3 font-mono bg-gray-50 px-2 py-1 rounded truncate">
                      {template.subject}
                    </p>
                    <p className="text-sm text-gray-600 line-clamp-3 mb-4">
                      {template.body}
                    </p>
                    <button
                      onClick={() => useTemplate(template)}
                      className="w-full px-4 py-2 bg-[#c5f82a] text-black rounded-lg font-medium hover:bg-[#b5e825] transition-colors text-sm"
                    >
                      Use This Template
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h2 className="text-lg font-bold text-gray-900 mb-4">Non-Tech Role Templates</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {PREDEFINED_TEMPLATES.nontech.map((template, idx) => (
                  <div
                    key={idx}
                    className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-md transition-all"
                  >
                    <div className="flex items-start justify-between mb-3">
                      <h3 className="font-semibold text-gray-900">{template.name}</h3>
                    </div>
                    <p className="text-sm text-gray-500 mb-3 font-mono bg-gray-50 px-2 py-1 rounded truncate">
                      {template.subject}
                    </p>
                    <p className="text-sm text-gray-600 line-clamp-3 mb-4">
                      {template.body}
                    </p>
                    <button
                      onClick={() => useTemplate(template)}
                      className="w-full px-4 py-2 bg-[#c5f82a] text-black rounded-lg font-medium hover:bg-[#b5e825] transition-colors text-sm"
                    >
                      Use This Template
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-lg shadow-xl">
            <div className="flex items-center justify-between p-6 border-b border-gray-100">
              <h2 className="text-xl font-bold text-gray-900">
                {editingTemplate ? "Edit Template" : "Create Template"}
              </h2>
              <button
                onClick={() => setIsModalOpen(false)}
                className="p-2 rounded-lg hover:bg-gray-100 transition-colors"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>
            </div>

            <div className="p-6 space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Template Name
                </label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={e => setFormData({ ...formData, name: e.target.value })}
                  placeholder="e.g., Introduction"
                  className="w-full px-4 py-3 border border-black rounded-xl focus:outline-none focus:ring-2 focus:ring-black focus:border-transparent text-gray-900 bg-white"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Subject
                </label>
                <input
                  type="text"
                  value={formData.subject}
                  onChange={e => setFormData({ ...formData, subject: e.target.value })}
                  placeholder="e.g., Quick intro from [Your Name]"
                  className="w-full px-4 py-3 border border-black rounded-xl focus:outline-none focus:ring-2 focus:ring-black focus:border-transparent text-gray-900 bg-white"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Template Body
                </label>
                <textarea
                  value={formData.body}
                  onChange={e => setFormData({ ...formData, body: e.target.value })}
                  placeholder="Enter your email template..."
                  rows={8}
                  className="w-full px-4 py-3 border border-black rounded-xl focus:outline-none focus:ring-2 focus:ring-black focus:border-transparent resize-none text-gray-900 bg-white"
                />
              </div>
            </div>

            <div className="flex gap-3 p-6 border-t border-gray-100">
              <button
                onClick={() => setIsModalOpen(false)}
                className="flex-1 px-4 py-3 border border-gray-200 rounded-xl font-medium text-gray-700 hover:bg-gray-50 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleSubmit}
                disabled={saving}
                className="flex-1 px-4 py-3 bg-[#c5f82a] rounded-xl font-medium text-black hover:bg-[#b5e825] transition-colors disabled:opacity-50 flex items-center justify-center gap-2"
              >
                {saving && <Loader2 className="w-4 h-4 animate-spin" />}
                {editingTemplate ? "Save Changes" : "Create Template"}
              </button>
            </div>
          </div>
        </div>
      )}
    </AppLayout>
  )
}
