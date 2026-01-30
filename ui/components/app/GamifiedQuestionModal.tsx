"use client"

import { X, Sparkles } from "lucide-react"
import { useState } from "react"
import { toast } from "sonner"

interface GamifiedQuestionModalProps {
  isOpen: boolean
  onClose: () => void
  question: string
  benefit: string
  placeholder: string
  fieldKey: string
  onSubmit: (value: string) => void
}

export function GamifiedQuestionModal({
  isOpen,
  onClose,
  question,
  benefit,
  placeholder,
  onSubmit
}: GamifiedQuestionModalProps) {
  const [value, setValue] = useState("")

  if (!isOpen) return null

  const handleSubmit = () => {
    if (value.trim()) {
      onSubmit(value.trim())
      setValue("")
      onClose()
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl max-w-md w-full p-6 relative animate-in fade-in zoom-in duration-200">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-1 hover:bg-gray-100 rounded-full"
        >
          <X className="w-5 h-5 text-gray-500" />
        </button>

        <div className="flex items-center gap-3 mb-4">
          <div className="w-12 h-12 bg-[#c5f82a] rounded-xl flex items-center justify-center flex-shrink-0">
            <Sparkles className="w-6 h-6 text-black" />
          </div>
          <div className="min-w-0 flex-1">
            <h3 className="font-semibold text-gray-900">Quick Question!</h3>
            <p className="text-sm text-[#c5f82a] font-medium">{benefit}</p>
          </div>
        </div>

        <p className="text-gray-700 mb-4">{question}</p>

        <input
          type="text"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder={placeholder}
          className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#c5f82a] focus:border-transparent mb-4 text-gray-900 bg-white placeholder:text-gray-400"
          onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
        />

        <div className="flex gap-3">
          <button
            onClick={() => {
              toast("Skipped for now", { description: "You can update this later in your profile" })
              onClose()
            }}
            className="flex-1 py-2.5 border border-gray-200 rounded-xl text-gray-600 font-medium hover:bg-gray-50 transition-colors"
          >
            Skip for now
          </button>
          <button
            onClick={handleSubmit}
            disabled={!value.trim()}
            className="flex-1 py-2.5 bg-[#c5f82a] text-black rounded-xl font-medium hover:bg-[#b5e825] transition-colors disabled:opacity-50"
          >
            Save & Continue
          </button>
        </div>
      </div>
    </div>
  )
}
