export function PlatformCards() {
  const platforms = [
    { name: "Indeed", description: "Job search engine" },
    { name: "Glassdoor", description: "Company reviews & jobs" },
    { name: "ZipRecruiter", description: "Job marketplace" },
    { name: "Dice", description: "Tech jobs" },
    { name: "Lever", description: "Application Tracking System" },
    { name: "SimplyHired", description: "Job board" },
  ]

  return (
    <div className="flex flex-col items-center mt-12">
      <h2 className="text-2xl font-semibold text-[#0f172a] mb-8">Integrated Job Platforms</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 max-w-5xl w-full">
        {platforms.map((platform) => (
          <div
            key={platform.name}
            className="bg-white border border-gray-200 rounded-xl p-6 hover:shadow-md transition-shadow"
          >
            <div className="w-12 h-12 bg-gray-100 rounded-lg mb-4 flex items-center justify-center">
              <div className="w-8 h-8 bg-gray-300 rounded"></div>
            </div>
            <h3 className="font-semibold text-[#0f172a] mb-1">{platform.name}</h3>
            <p className="text-sm text-gray-600">{platform.description}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
