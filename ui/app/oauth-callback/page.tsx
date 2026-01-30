"use client"

import { useEffect } from "react"
import { useSearchParams } from "next/navigation"

/**
 * OAuth callback page that closes the popup window after successful authentication.
 * 
 * This page is loaded in the popup window after Google OAuth redirects back.
 * It sends a message to the parent window and closes itself.
 */
export default function OAuthCallbackPage() {
  const searchParams = useSearchParams()
  const oauthStatus = searchParams.get("oauth")
  const error = searchParams.get("error")

  useEffect(() => {
    // Send message to parent window
    if (window.opener) {
      if (oauthStatus === "success") {
        window.opener.postMessage(
          { type: "oauth_success" },
          window.location.origin
        )
      } else if (oauthStatus === "error") {
        window.opener.postMessage(
          { 
            type: "oauth_error", 
            error: error || "OAuth authentication failed" 
          },
          window.location.origin
        )
      }
    }

    // Close the popup after a short delay
    setTimeout(() => {
      window.close()
    }, 500)
  }, [oauthStatus, error])

  return (
    <div className="flex items-center justify-center min-h-screen bg-gray-50">
      <div className="text-center">
        {oauthStatus === "success" ? (
          <>
            <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg
                className="w-8 h-8 text-green-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M5 13l4 4L19 7"
                />
              </svg>
            </div>
            <h2 className="text-xl font-semibold text-gray-900 mb-2">
              Successfully Connected!
            </h2>
            <p className="text-gray-600">Closing window...</p>
          </>
        ) : (
          <>
            <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg
                className="w-8 h-8 text-red-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </div>
            <h2 className="text-xl font-semibold text-gray-900 mb-2">
              Connection Failed
            </h2>
            <p className="text-gray-600">{error || "An error occurred"}</p>
            <p className="text-sm text-gray-500 mt-2">Closing window...</p>
          </>
        )}
      </div>
    </div>
  )
}
