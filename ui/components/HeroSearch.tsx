"use client"

import { ArrowRight, Play, CheckCircle2, Zap, Layout, Trophy } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useRouter } from "next/navigation"

export function HeroSearch() {
  const router = useRouter()

  const handleGetStarted = () => {
    router.push("/dashboard")
  }

  return (
    <div className="grid lg:grid-cols-2 gap-12 items-end py-6 md:py-10">
      {/* Left Column - Content */}
      <div
        className="flex flex-col items-start text-left space-y-8"
      >
        <div className="inline-flex items-center gap-2 px-4 py-2 bg-[#0f172a] text-white rounded-full text-sm font-medium tracking-wide">
          <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse"></span>
          INTELLIGENT JOB SEARCH AGENT
        </div>

        <h1 className="text-5xl md:text-7xl font-black tracking-tight text-[#0f172a] leading-[0.9]">
          Supercharge <br />
          <span className="text-blue-600">your career</span>
        </h1>

        <p className="text-xl text-gray-600 max-w-lg leading-relaxed">
          Zero hassle. Automated applications. The intelligent way to land your dream job across every platform.
        </p>

        <div className="flex flex-wrap items-center gap-4 w-full">
          <Button
            onClick={handleGetStarted}
            className="h-14 px-8 rounded-full bg-[oklch(20.8%_0.042_265.755)] hover:bg-[oklch(20.8%_0.042_265.755)]/90 text-white text-lg font-semibold shadow-xl shadow-blue-900/20 transition-all hover:scale-105"
          >
            Get Started <ArrowRight className="ml-2 w-5 h-5" />
          </Button>

          <Button
            variant="outline"
            className="h-14 px-8 rounded-full border-2 border-gray-200 hover:border-blue-600 hover:text-blue-600 text-gray-700 text-lg font-semibold bg-transparent transition-all hover:scale-105"
            onClick={() => document.getElementById('demo-video')?.scrollIntoView({ behavior: 'smooth' })}
          >
            Watch Demo <Play className="ml-2 w-5 h-5 fill-current" />
          </Button>
        </div>

        <div className="flex items-center gap-6 pt-4 text-sm font-medium text-gray-500">
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-yellow-500 fill-current" />
            <span>AI Powered</span>
          </div>
          <div className="flex items-center gap-2">
            <Layout className="w-4 h-4 text-blue-500" />
            <span>Multi-Platform</span>
          </div>
          <div className="flex items-center gap-2">
            <Trophy className="w-4 h-4 text-green-500" />
            <span>Success Focused</span>
          </div>
        </div>
      </div>

      {/* Right Column - Visual */}
      <div className="relative hidden lg:block h-[600px] w-full">
        <div className="absolute inset-0 bg-gradient-to-tr from-blue-50 to-transparent rounded-[3rem] transform rotate-3 scale-95" />

        {/* Realistic MacBook Laptop */}
        <div
          className="absolute top-1/2 left-[60%] -translate-x-1/2 -translate-y-1/2 transform -rotate-2 hover:rotate-0 transition-transform duration-700"
        >

          {/* Screen Lid */}
          <div className="relative" style={{ perspective: '1000px' }}>
            {/* Screen outer shell - aluminum */}
            <div
              className="w-[480px] rounded-t-[16px] p-[3px] relative"
              style={{
                background: 'linear-gradient(180deg, #d1d1d6 0%, #a8a8ad 50%, #8e8e93 100%)',
                boxShadow: '0 -2px 20px rgba(0,0,0,0.1), inset 0 1px 0 rgba(255,255,255,0.5)'
              }}
            >
              {/* Inner bezel - black */}
              <div
                className="bg-[#0d0d0d] rounded-t-[13px] p-[6px] relative"
                style={{ boxShadow: 'inset 0 0 10px rgba(0,0,0,0.8)' }}
              >
                {/* Camera housing */}
                <div className="absolute top-[3px] left-1/2 -translate-x-1/2 flex items-center gap-1 z-10">
                  <div className="w-[6px] h-[6px] rounded-full bg-[#1a1a1a] border border-[#333] flex items-center justify-center">
                    <div className="w-[2px] h-[2px] rounded-full bg-[#0a3d0a]"></div>
                  </div>
                </div>

                {/* Screen display */}
                <div
                  className="w-full aspect-[16/10] rounded-[2px] overflow-hidden flex flex-col relative"
                  style={{
                    boxShadow: '0 0 0 1px rgba(0,0,0,0.3)',
                    background: '#fff'
                  }}
                >
                  {/* Screen reflection overlay */}
                  <div
                    className="absolute inset-0 pointer-events-none z-30"
                    style={{
                      background: 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, transparent 40%, transparent 60%, rgba(255,255,255,0.03) 100%)'
                    }}
                  ></div>

                  {/* Header */}
                  <div className="h-[35%] bg-[oklch(20.8%_0.042_265.755)] p-5 flex flex-col justify-between relative overflow-hidden">
                    <div className="absolute inset-0 bg-black/10" />
                    <div className="relative z-10 w-10 h-10 bg-white/20 backdrop-blur-md rounded-lg flex items-center justify-center">
                      <Zap className="w-5 h-5 text-white" />
                    </div>
                    <div className="relative z-10 text-white">
                      <div className="font-bold text-lg">Daily Summary</div>
                      <div className="opacity-80 text-xs">January 18, 2026</div>
                    </div>
                  </div>

                  {/* Content Grid */}
                  <div className="flex-1 p-4 bg-gray-50/80 grid grid-cols-2 gap-2.5">
                    <div className="bg-white p-2.5 rounded-md shadow-sm border border-gray-100 flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold text-xs">L</div>
                      <div>
                        <div className="font-bold text-gray-800 text-xs">LinkedIn</div>
                        <div className="text-[10px] text-green-600 flex items-center gap-0.5">
                          <CheckCircle2 size={8} /> Applied Successfully
                        </div>
                      </div>
                    </div>

                    <div className="bg-white p-2.5 rounded-md shadow-sm border border-gray-100 flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-600 font-bold text-xs">I</div>
                      <div>
                        <div className="font-bold text-gray-800 text-xs">Indeed</div>
                        <div className="text-[10px] text-green-600 flex items-center gap-0.5">
                          <CheckCircle2 size={8} /> Applied Successfully
                        </div>
                      </div>
                    </div>

                    <div className="bg-white p-2.5 rounded-md shadow-sm border border-gray-100 flex items-center gap-2.5 opacity-50">
                      <div className="w-8 h-8 rounded-full bg-rose-100 flex items-center justify-center text-rose-600 font-bold text-xs">W</div>
                      <div>
                        <div className="font-bold text-gray-800 text-xs">Wellfound</div>
                        <div className="text-[10px] text-gray-400">Processing...</div>
                      </div>
                    </div>

                    <div className="bg-white p-2.5 rounded-md shadow-sm border border-gray-100 flex flex-col justify-center">
                      <div className="flex justify-between items-center text-[10px] font-semibold text-gray-800 mb-1">
                        <span>Success Rate</span>
                        <span className="text-green-600">92%</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-1">
                        <div className="bg-green-500 h-1 rounded-full w-[92%]"></div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Bottom chin/hinge connector */}
            <div
              className="w-[480px] h-[6px] mx-auto"
              style={{
                background: 'linear-gradient(180deg, #8e8e93 0%, #636366 100%)',
                borderRadius: '0 0 4px 4px'
              }}
            ></div>
          </div>

          {/* Keyboard Base */}
          <div className="relative -mt-[1px]">
            {/* Base body */}
            <div
              className="w-[520px] h-[28px] mx-auto rounded-b-xl relative overflow-hidden"
              style={{
                background: 'linear-gradient(180deg, #c7c7cc 0%, #aeaeb2 30%, #8e8e93 100%)',
                boxShadow: '0 8px 30px rgba(0,0,0,0.25), inset 0 1px 0 rgba(255,255,255,0.3)'
              }}
            >
              {/* Keyboard area hint */}
              <div
                className="absolute top-[4px] left-1/2 -translate-x-1/2 w-[90%] h-[12px] rounded-sm"
                style={{
                  background: 'linear-gradient(180deg, #3a3a3c 0%, #2c2c2e 100%)',
                  boxShadow: 'inset 0 1px 2px rgba(0,0,0,0.5)'
                }}
              >
                {/* Key rows suggestion */}
                <div className="flex gap-[2px] justify-center pt-[2px]">
                  {[...Array(14)].map((_, i) => (
                    <div key={i} className="w-[20px] h-[3px] bg-[#1c1c1e] rounded-[1px]"></div>
                  ))}
                </div>
                <div className="flex gap-[2px] justify-center pt-[1px]">
                  {[...Array(13)].map((_, i) => (
                    <div key={i} className="w-[22px] h-[3px] bg-[#1c1c1e] rounded-[1px]"></div>
                  ))}
                </div>
              </div>

              {/* Trackpad hint */}
              <div
                className="absolute bottom-[3px] left-1/2 -translate-x-1/2 w-[80px] h-[6px] rounded-sm"
                style={{
                  background: 'linear-gradient(180deg, #636366 0%, #48484a 100%)',
                  boxShadow: 'inset 0 1px 1px rgba(0,0,0,0.3)'
                }}
              ></div>
            </div>

            {/* Front edge */}
            <div
              className="w-[524px] h-[3px] mx-auto rounded-b-lg"
              style={{
                background: 'linear-gradient(180deg, #8e8e93 0%, #636366 100%)',
                boxShadow: '0 2px 8px rgba(0,0,0,0.2)'
              }}
            ></div>
          </div>

          {/* Shadow under laptop */}
          <div
            className="absolute -bottom-4 left-1/2 -translate-x-1/2 w-[400px] h-[20px] rounded-full"
            style={{
              background: 'radial-gradient(ellipse, rgba(0,0,0,0.15) 0%, transparent 70%)'
            }}
          ></div>
        </div>
      </div>
    </div>
  )
}
