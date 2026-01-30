import { NextRequest, NextResponse } from "next/server"

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001"

/**
 * Google OAuth callback handler.
 * 
 * This route handles the OAuth callback from Google and proxies it to the backend.
 * It bypasses NextAuth's catch-all route by being more specific.
 */
export async function GET(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams
    const code = searchParams.get("code")
    const state = searchParams.get("state")
    const error = searchParams.get("error")

    // Handle OAuth errors
    if (error) {
      console.error("Google OAuth error:", error)
      const errorDescription = searchParams.get("error_description") || error
      // Redirect to oauth-callback page which will close the popup
      const callbackUrl = new URL("/oauth-callback", request.url)
      callbackUrl.searchParams.set("oauth", "error")
      callbackUrl.searchParams.set("error", errorDescription)
      return NextResponse.redirect(callbackUrl)
    }

    // Validate required parameters
    if (!code || !state) {
      console.error("Missing OAuth parameters:", { code: !!code, state: !!state })
      const callbackUrl = new URL("/oauth-callback", request.url)
      callbackUrl.searchParams.set("oauth", "error")
      callbackUrl.searchParams.set("error", "Missing authorization code or state")
      return NextResponse.redirect(callbackUrl)
    }

    // Proxy the callback to the backend
    // Note: The backend endpoint doesn't require auth - it gets user_id from state
    const backendUrl = new URL(`${API_BASE_URL}/api/auth/google/callback`)
    backendUrl.searchParams.set("code", code)
    backendUrl.searchParams.set("state", state)

    // Forward the request to the backend
    const response = await fetch(backendUrl.toString(), {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        // Forward any cookies for authentication (though not required for this endpoint)
        Cookie: request.headers.get("cookie") || "",
      },
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: "OAuth callback failed" }))
      console.error("Backend OAuth callback failed:", errorData)
      
      const callbackUrl = new URL("/oauth-callback", request.url)
      callbackUrl.searchParams.set("oauth", "error")
      callbackUrl.searchParams.set("error", errorData.detail || "Failed to connect Google account")
      return NextResponse.redirect(callbackUrl)
    }

    // Success - redirect to oauth-callback page which will close the popup
    // If opened in popup, it will close itself. If opened in main window, redirect to dashboard.
    const callbackUrl = new URL("/oauth-callback", request.url)
    callbackUrl.searchParams.set("oauth", "success")
    return NextResponse.redirect(callbackUrl)
  } catch (error) {
    console.error("OAuth callback handler error:", error)
    const callbackUrl = new URL("/oauth-callback", request.url)
    callbackUrl.searchParams.set("oauth", "error")
    callbackUrl.searchParams.set("error", error instanceof Error ? error.message : "Unknown error")
    return NextResponse.redirect(callbackUrl)
  }
}
