"use client"

import { useState, useEffect, useRef } from "react"
import { Mail, CheckCircle2, XCircle, Loader2, ExternalLink, AlertCircle } from "lucide-react"
import { getGoogleOAuthUrl, getGoogleOAuthStatus, GoogleOAuthStatus } from "@/lib/api"
import { toast } from "sonner"

export function GoogleOAuthConnect() {
  const [status, setStatus] = useState<GoogleOAuthStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [connecting, setConnecting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const popupIntervalRef = useRef<NodeJS.Timeout | null>(null)
  const messageHandlerRef = useRef<((event: MessageEvent) => void) | null>(null)

  const fetchStatus = async () => {
    try {
      setError(null)
      const statusData = await getGoogleOAuthStatus()
      setStatus(statusData)
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Failed to check connection status"
      // Check if it's a configuration error
      if (errorMessage.includes("not configured") || errorMessage.includes("credentials")) {
        setError("Google OAuth is not configured on the server. Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in the backend .env file. See GOOGLE_OAUTH_SETUP.md for instructions.")
      } else {
        setError(errorMessage)
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchStatus()
    
    // Check for OAuth callback success (when opened in main window, not popup)
    const urlParams = new URLSearchParams(window.location.search)
    if (urlParams.get("oauth") === "success") {
      // Refresh status after successful OAuth
      setTimeout(() => {
        fetchStatus()
        toast.success("Google account connected!", { description: "Email reading features are now enabled" })
        // Remove query param from URL
        window.history.replaceState({}, "", window.location.pathname)
      }, 1000)
    } else if (urlParams.get("oauth") === "error") {
      const errorMsg = urlParams.get("error") || "Failed to connect Google account"
      setError(errorMsg)
      toast.error("Connection failed", { description: errorMsg })
      // Remove query param from URL
      window.history.replaceState({}, "", window.location.pathname)
    }
  }, [])

  const handleConnect = async () => {
    try {
      setConnecting(true)
      setError(null)
      let url: string
      try {
        const response = await getGoogleOAuthUrl()
        url = response.url
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : "Failed to get OAuth URL"
        if (errorMessage.includes("not configured") || errorMessage.includes("credentials")) {
          throw new Error("Google OAuth is not configured on the server. Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in the backend .env file. See GOOGLE_OAUTH_SETUP.md for detailed setup instructions.")
        }
        throw err
      }
      
      // Open OAuth URL in a popup window
      const width = 500
      const height = 600
      const left = window.screen.width / 2 - width / 2
      const top = window.screen.height / 2 - height / 2
      
      const popup = window.open(
        url,
        "Google OAuth",
        `width=${width},height=${height},left=${left},top=${top},toolbar=no,menubar=no,scrollbars=yes,resizable=yes`
      )

      // Cleanup function
      const cleanup = () => {
        if (popupIntervalRef.current) {
          clearInterval(popupIntervalRef.current)
          popupIntervalRef.current = null
        }
        if (messageHandlerRef.current) {
          window.removeEventListener("message", messageHandlerRef.current)
          messageHandlerRef.current = null
        }
      }

      // Poll for popup closure, redirect, or message
      popupIntervalRef.current = setInterval(() => {
        if (popup?.closed) {
          cleanup()
          setConnecting(false)
          // Refresh status after popup closes
          setTimeout(async () => {
            await fetchStatus()
            if (status?.connected) {
              toast.success("Google account connected!", { description: "Email reading features are now enabled" })
            }
          }, 1000)
          return
        }

        // Check if popup has redirected to oauth-callback or dashboard with success
        try {
          // Access popup's location (may throw if cross-origin)
          const popupUrl = popup?.location.href
          if (popupUrl && (popupUrl.includes('/oauth-callback') || popupUrl.includes('/dashboard'))) {
            const popupUrlObj = new URL(popupUrl)
            if (popupUrlObj.searchParams.get('oauth') === 'success') {
              // Success! Close the popup
              cleanup()
              popup?.close()
              setConnecting(false)
              // Refresh status
              setTimeout(async () => {
                await fetchStatus()
                toast.success("Google account connected!", { description: "Email reading features are now enabled" })
              }, 500)
            } else if (popupUrlObj.searchParams.get('oauth') === 'error') {
              // Error occurred
              cleanup()
              popup?.close()
              setConnecting(false)
              const errorMsg = popupUrlObj.searchParams.get('error') || "Failed to connect Google account"
              setError(errorMsg)
              toast.error("Connection failed", { description: errorMsg })
            }
          }
        } catch (e) {
          // Cross-origin or other error - can't access popup location
          // This is normal during OAuth flow, continue polling
        }
      }, 500)

      // Listen for postMessage from popup
      messageHandlerRef.current = (event: MessageEvent) => {
        // Only accept messages from same origin
        if (event.origin !== window.location.origin) {
          return
        }

        if (event.data.type === "oauth_success") {
          cleanup()
          popup?.close()
          setConnecting(false)
          setTimeout(async () => {
            await fetchStatus()
            toast.success("Google account connected!", { description: "Email reading features are now enabled" })
          }, 500)
        } else if (event.data.type === "oauth_error") {
          cleanup()
          popup?.close()
          setConnecting(false)
          const errorMsg = event.data.error || "Failed to connect Google account"
          setError(errorMsg)
          toast.error("Connection failed", { description: errorMsg })
        }
      }
      window.addEventListener("message", messageHandlerRef.current)
    } catch (err) {
      // Cleanup on error
      if (popupIntervalRef.current) {
        clearInterval(popupIntervalRef.current)
        popupIntervalRef.current = null
      }
      if (messageHandlerRef.current) {
        window.removeEventListener("message", messageHandlerRef.current)
        messageHandlerRef.current = null
      }
      const errorMessage = err instanceof Error ? err.message : "Failed to initiate Google OAuth"
      setError(errorMessage)
      toast.error("Connection failed", { description: errorMessage })
      setConnecting(false)
    }
  }

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (popupIntervalRef.current) {
        clearInterval(popupIntervalRef.current)
      }
      if (messageHandlerRef.current) {
        window.removeEventListener("message", messageHandlerRef.current)
      }
    }
  }, [])

  // If connected, don't render anything
  if (status?.connected) {
    return null
  }

  if (loading) {
    return (
      <div className="bg-white rounded-2xl p-6 border border-gray-100">
        <div className="flex items-center gap-3 mb-4">
          <Mail className="w-5 h-5 text-gray-400" />
          <h3 className="text-lg font-semibold text-gray-900">Google Account</h3>
        </div>
        <div className="flex items-center justify-center py-8">
          <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-2xl p-6 border border-gray-100">
      <div className="flex items-center gap-3 mb-4">
        <Mail className="w-5 h-5 text-gray-400" />
        <div className="flex-1">
          <h3 className="text-lg font-semibold text-gray-900">Google Account</h3>
          <p className="text-sm text-gray-500">Connect your Google account to enable email reading for OTP extraction</p>
        </div>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-500" />
            <p className="text-sm text-red-700">{error}</p>
          </div>
        </div>
      )}

      {status && !status.configured ? (
        <div className="space-y-4">
          <div className="flex items-center gap-2 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
            <AlertCircle className="w-5 h-5 text-yellow-600" />
            <div className="flex-1">
              <p className="text-sm font-medium text-yellow-900">Not Configured</p>
              <p className="text-xs text-yellow-700">
                Google OAuth is not configured on the server. Email reading features will not work.
              </p>
            </div>
          </div>

          <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
            <p className="text-sm font-medium text-gray-900 mb-2">Setup Instructions:</p>
            <ol className="text-xs text-gray-700 space-y-1 list-decimal list-inside">
              <li>Go to <a href="https://console.cloud.google.com/apis/credentials" target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">Google Cloud Console</a></li>
              <li>Create OAuth 2.0 Client ID credentials</li>
              <li>Add to backend .env file:
                <pre className="mt-1 p-2 bg-gray-100 rounded text-xs overflow-x-auto">
{`GOOGLE_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_client_secret
GOOGLE_REDIRECT_URI=http://localhost:3000/api/auth/google/callback`}
                </pre>
              </li>
              <li>See <code className="bg-gray-200 px-1 rounded">GOOGLE_OAUTH_SETUP.md</code> for detailed instructions</li>
              <li>Restart the backend server</li>
            </ol>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="flex items-center gap-2 p-3 bg-gray-50 border border-gray-200 rounded-lg">
            <XCircle className="w-5 h-5 text-gray-400" />
            <div className="flex-1">
              <p className="text-sm font-medium text-gray-900">Not Connected</p>
              <p className="text-xs text-gray-600">Connect to enable OTP extraction from emails</p>
            </div>
          </div>

          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
            <p className="text-xs text-blue-900 mb-2 font-medium">What this enables:</p>
            <ul className="text-xs text-blue-800 space-y-1">
              <li className="flex items-start gap-2">
                <span className="text-blue-500 mt-0.5">•</span>
                <span>Automatically extract OTP codes from verification emails</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-blue-500 mt-0.5">•</span>
                <span>Read recent emails to find verification links</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-blue-500 mt-0.5">•</span>
                <span>Help complete forms that require email verification</span>
              </li>
            </ul>
          </div>

          <button
            onClick={handleConnect}
            disabled={connecting}
            className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {connecting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Connecting...
              </>
            ) : (
              <>
                <ExternalLink className="w-4 h-4" />
                Connect Google Account
              </>
            )}
          </button>
        </div>
      )}
    </div>
  )
}
