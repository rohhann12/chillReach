"use client"

import { X } from "lucide-react"
import { Select } from "@/components/ui/select"
import { Button } from "@/components/ui/button"

export function FilterRow() {
  return (
    <div className="flex items-center gap-4 max-w-4xl mx-auto w-full mt-6 flex-nowrap">
      <Select className="w-40">
        <option>Experience</option>
      </Select>
      <Select className="w-40">
        <option>Date posted</option>
      </Select>
      <Select className="w-40">
        <option>Job Type</option>
      </Select>
      <Select className="w-40 ml-auto">
        <option>Additional Filters</option>
      </Select>
      <Button
        className="h-10 w-40 bg-[#1e293b] text-white border border-input rounded-md px-3 py-2 text-sm hover:bg-[#1e293b]/90"
      >
        <X className="w-4 h-4 mr-1" />
        Clear all
      </Button>
    </div>
  )
}
