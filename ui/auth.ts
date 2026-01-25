import NextAuth from "next-auth"
import Credentials from "next-auth/providers/credentials"

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [
    Credentials({
      credentials: {
        email: { label: "Email", type: "email" },
        password: { label: "Password", type: "password" },
        firstName: { label: "First Name", type: "text" },
        lastName: { label: "Last Name", type: "text" },
      },
      authorize: async (credentials) => {
        // For demo purposes, accept any credentials
        // In production, validate against your database
        const creds = credentials as any
        if (creds?.email && creds?.password) {
          const firstName = creds.firstName as string || "User"
          const lastName = creds.lastName as string || ""
          const name = `${firstName} ${lastName}`.trim()

          return {
            id: "1",
            email: credentials.email as string,
            name: name,
          }
        }
        return null
      },
    }),
  ],
  pages: {
    signIn: "/",
  },
  callbacks: {
    authorized: async ({ auth }) => {
      return !!auth
    },
  },
})
