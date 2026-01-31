"use client"

import { useState, useRef } from "react"
import { AppNavbar } from "@/components/AppNavbar"
import { FileText, Upload, CheckCircle, AlertCircle, Loader } from "lucide-react"
import { parseResume } from "@/lib/api"

export default function ResumePage() {
  const [isUploading, setIsUploading] = useState(false)
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [parsedData, setParsedData] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [dragActive, setDragActive] = useState(false)

  const handleFileSelect = async (file: File) => {
    if (!file.type.includes("pdf") && !file.name.endsWith(".doc") && !file.name.endsWith(".docx")) {
      setError("Please upload a PDF, DOC, or DOCX file")
      return
    }

    setError(null)
    setIsUploading(true)
    setUploadedFile(file)

    try {
      const result = await parseResume(file)

      if (result.success && result.data) {
        setParsedData(result.data)
      } else {
        setError(result.error || "Failed to parse resume")
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to parse resume")
      setUploadedFile(null)
      setParsedData(null)
    } finally {
      setIsUploading(false)
    }
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) handleFileSelect(file)
  }

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true)
    } else if (e.type === "dragleave") {
      setDragActive(false)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)

    const file = e.dataTransfer.files?.[0]
    if (file) handleFileSelect(file)
  }

  const handleUploadClick = () => {
    fileInputRef.current?.click()
  }

  const handleReset = () => {
    setUploadedFile(null)
    setParsedData(null)
    setError(null)
    if (fileInputRef.current) fileInputRef.current.value = ""
  }

  return (
    <div className="min-h-screen bg-slate-100">
      <AppNavbar />
      <main className="pt-32 pb-16 max-w-4xl mx-auto px-4">
        <div className="text-center mb-16">
          <div className="inline-flex items-center gap-2 px-4 py-2 bg-green-50 text-green-600 rounded-full text-sm font-medium mb-4">
            <FileText className="w-4 h-4" />
            Resume Parser
          </div>
          <h1 className="text-4xl font-bold text-[#0f172a] mb-4">
            Upload Your Resume
          </h1>
          <p className="text-gray-500 text-lg">
            Upload your resume to parse and extract key information.
          </p>
        </div>

        {!uploadedFile && !parsedData ? (
          <div
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            className={`max-w-2xl mx-auto p-12 rounded-2xl border-2 border-dashed transition-colors cursor-pointer ${
              dragActive
                ? "bg-blue-50 border-blue-400"
                : "bg-white border-gray-300 hover:border-gray-400"
            }`}
            onClick={handleUploadClick}
          >
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleInputChange}
              accept=".pdf,.doc,.docx"
              className="hidden"
              disabled={isUploading}
            />

            <div className="flex flex-col items-center gap-4">
              <div className="w-16 h-16 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center">
                <Upload className="w-8 h-8" />
              </div>
              <div className="text-center">
                <h3 className="text-xl font-semibold text-gray-900 mb-2">
                  Drag and drop your resume
                </h3>
                <p className="text-gray-600 mb-2">or click to browse</p>
                <p className="text-sm text-gray-500">
                  Supports PDF, DOC, and DOCX files
                </p>
              </div>
              {isUploading && (
                <div className="flex items-center gap-2 text-blue-600 mt-4">
                  <Loader className="w-4 h-4 animate-spin" />
                  <span className="text-sm font-medium">Parsing resume...</span>
                </div>
              )}
            </div>
          </div>
        ) : isUploading ? (
          <div className="max-w-2xl mx-auto bg-white p-12 rounded-2xl border border-gray-200 text-center">
            <Loader className="w-12 h-12 text-blue-600 mx-auto animate-spin mb-4" />
            <p className="text-lg font-medium text-gray-900">
              Parsing your resume...
            </p>
            <p className="text-gray-600 mt-2">
              This may take a moment
            </p>
          </div>
        ) : error ? (
          <div className="max-w-2xl mx-auto bg-white p-8 rounded-2xl border border-red-200">
            <div className="flex gap-4">
              <AlertCircle className="w-6 h-6 text-red-500 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <h3 className="font-semibold text-red-900 mb-2">
                  Failed to parse resume
                </h3>
                <p className="text-red-700 text-sm mb-4">{error}</p>
                <button
                  onClick={handleReset}
                  className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors text-sm font-medium"
                >
                  Try Again
                </button>
              </div>
            </div>
          </div>
        ) : parsedData ? (
          <div className="max-w-4xl mx-auto">
            <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden shadow-lg">
              {/* Success Header */}
              <div className="bg-green-50 border-b border-green-200 p-6">
                <div className="flex items-center gap-3 mb-4">
                  <CheckCircle className="w-6 h-6 text-green-600" />
                  <h2 className="text-2xl font-bold text-green-900">
                    Resume Parsed Successfully
                  </h2>
                </div>
                <p className="text-green-700 text-sm">
                  File: <span className="font-medium">{uploadedFile?.name}</span>
                </p>
              </div>

              {/* Content */}
              <div className="p-8">
                {/* Metadata */}
                {parsedData.metadata && (
                  <div className="mb-8 pb-8 border-b border-gray-200">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">
                      File Information
                    </h3>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-gray-600">Filename</p>
                        <p className="font-medium text-gray-900">
                          {parsedData.metadata.filename}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-600">Pages</p>
                        <p className="font-medium text-gray-900">
                          {parsedData.metadata.page_count}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-600">Type</p>
                        <p className="font-medium text-gray-900">
                          {parsedData.metadata.is_scanned ? "Scanned (Image)" : "Text-based"}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-600">OCR Applied</p>
                        <p className="font-medium text-gray-900">
                          {parsedData.metadata.ocr_applied ? "Yes" : "No"}
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Key-Value Pairs */}
                {parsedData.key_values && parsedData.key_values.length > 0 && (
                  <div className="mb-8 pb-8 border-b border-gray-200">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">
                      Extracted Information
                    </h3>
                    <div className="space-y-3">
                      {parsedData.key_values.map((kv: any, idx: number) => (
                        <div key={idx} className="flex gap-4">
                          <div className="flex-shrink-0">
                            <p className="text-sm font-medium text-gray-600 min-w-32">
                              {kv.key}
                            </p>
                          </div>
                          <div className="flex-1">
                            <p className="text-gray-900">{kv.value}</p>
                            <p className="text-xs text-gray-500 mt-1">
                              Confidence: {kv.confidence}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Sections */}
                {parsedData.sections && parsedData.sections.length > 0 && (
                  <div className="mb-8">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">
                      Resume Sections
                    </h3>
                    <div className="space-y-6">
                      {parsedData.sections.map((section: any, idx: number) => (
                        <div key={idx}>
                          <h4 className="font-semibold text-gray-900 mb-2">
                            {section.title}
                          </h4>
                          <p className="text-gray-700 whitespace-pre-wrap text-sm">
                            {section.content}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Actions */}
              <div className="bg-gray-50 border-t border-gray-200 p-6 flex gap-3">
                <button
                  onClick={handleReset}
                  className="px-6 py-2.5 bg-gray-900 text-white rounded-lg hover:bg-gray-800 transition-colors font-medium"
                >
                  Upload Another Resume
                </button>
              </div>
            </div>
          </div>
        ) : null}
      </main>
    </div>
  )
}
