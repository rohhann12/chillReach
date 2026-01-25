"use client"

import { Play, Pause, Volume2, VolumeX, Maximize } from "lucide-react"
import { useState, useRef } from "react"

export function DemoVideo() {
    const [isPlaying, setIsPlaying] = useState(false)
    const [isMuted, setIsMuted] = useState(true)
    const videoRef = useRef<HTMLVideoElement>(null)

    const togglePlay = () => {
        if (videoRef.current) {
            if (isPlaying) {
                videoRef.current.pause()
            } else {
                videoRef.current.play()
            }
            setIsPlaying(!isPlaying)
        }
    }

    const toggleMute = () => {
        if (videoRef.current) {
            videoRef.current.muted = !isMuted
            setIsMuted(!isMuted)
        }
    }

    return (
        <div id="demo-video" className="w-full max-w-6xl mx-auto px-4 mt-16 mb-8 scroll-mt-24">
            {/* Header */}
            <div className="text-center mb-8">
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-blue-100 text-blue-600 rounded-full text-sm font-medium mb-4">
                    <Play className="w-4 h-4 fill-current" />
                    Product Demo
                </div>
                <h2 className="text-3xl font-bold text-[#0f172a]">See How It Works</h2>
                <p className="text-gray-500 mt-2 max-w-2xl mx-auto">
                    Watch our quick demo to see how GetYouJob automates your job search and helps you land your dream role.
                </p>
            </div>

            {/* Video Container */}
            <div className="relative rounded-2xl overflow-hidden bg-[#0f172a] shadow-2xl group">
                {/* Video */}
                <video
                    ref={videoRef}
                    className="w-full aspect-video object-cover"
                    muted={isMuted}
                    loop
                    playsInline
                    poster="https://images.unsplash.com/photo-1551434678-e076c223a692?w=1200&h=675&fit=crop"
                >
                    {/* Using a sample video from a public source */}
                    <source
                        src="https://www.w3schools.com/html/mov_bbb.mp4"
                        type="video/mp4"
                    />
                    Your browser does not support the video tag.
                </video>

                {/* Play Overlay */}
                {!isPlaying && (
                    <div
                        className="absolute inset-0 flex items-center justify-center bg-black/30 cursor-pointer transition-opacity"
                        onClick={togglePlay}
                    >
                        <div className="w-20 h-20 rounded-full bg-white/90 flex items-center justify-center shadow-lg hover:scale-110 transition-transform">
                            <Play className="w-8 h-8 text-[#0f172a] ml-1 fill-current" />
                        </div>
                    </div>
                )}

                {/* Controls */}
                <div className={`absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/80 to-transparent transition-opacity ${isPlaying ? 'opacity-0 group-hover:opacity-100' : 'opacity-100'}`}>
                    <div className="flex items-center gap-4">
                        <button
                            onClick={togglePlay}
                            className="w-10 h-10 rounded-full bg-white/20 hover:bg-white/30 flex items-center justify-center transition-colors"
                        >
                            {isPlaying ? (
                                <Pause className="w-5 h-5 text-white fill-current" />
                            ) : (
                                <Play className="w-5 h-5 text-white fill-current ml-0.5" />
                            )}
                        </button>

                        <div className="flex-1 h-1 bg-white/30 rounded-full overflow-hidden">
                            <div className="h-full bg-white w-0 rounded-full"></div>
                        </div>

                        <button
                            onClick={toggleMute}
                            className="w-10 h-10 rounded-full bg-white/20 hover:bg-white/30 flex items-center justify-center transition-colors"
                        >
                            {isMuted ? (
                                <VolumeX className="w-5 h-5 text-white" />
                            ) : (
                                <Volume2 className="w-5 h-5 text-white" />
                            )}
                        </button>

                        <button
                            className="w-10 h-10 rounded-full bg-white/20 hover:bg-white/30 flex items-center justify-center transition-colors"
                            onClick={() => videoRef.current?.requestFullscreen()}
                        >
                            <Maximize className="w-5 h-5 text-white" />
                        </button>
                    </div>
                </div>
            </div>

            {/* Features below video */}
            <div className="grid grid-cols-3 gap-6 mt-8">
                <div className="text-center p-4">
                    <div className="text-2xl font-bold text-[#0f172a]">2 min</div>
                    <div className="text-sm text-gray-500">Quick Setup</div>
                </div>
                <div className="text-center p-4">
                    <div className="text-2xl font-bold text-[#0f172a]">100+</div>
                    <div className="text-sm text-gray-500">Auto Applications</div>
                </div>
                <div className="text-center p-4">
                    <div className="text-2xl font-bold text-[#0f172a]">24/7</div>
                    <div className="text-sm text-gray-500">Job Monitoring</div>
                </div>
            </div>
        </div>
    )
}
