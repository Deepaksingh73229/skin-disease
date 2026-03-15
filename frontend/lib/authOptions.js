import GoogleProvider from "next-auth/providers/google";

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL;          // server-only, never exposed to browser
const BACKEND_TIMEOUT = 8_000;                            // ms — fail fast if FastAPI is unreachable

// ---------------------------------------------------------------------------
// Helper: call FastAPI to register a new user or sign in an existing one
// Returns the backend's own JWT payload { accessToken, userId, role, isNew }
// ---------------------------------------------------------------------------

async function syncUserWithBackend({ idToken, email, firstName, lastName, image }) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), BACKEND_TIMEOUT);

    try {
        const response = await fetch(`${BACKEND_URL}/api/v1/auth/google`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                // Send the raw Google id_token — FastAPI verifies it server-side
                // using google-auth-library and never trusts the body alone
                "Authorization": `Bearer ${idToken}`,
            },
            body: JSON.stringify({ email, firstName, lastName, image }),
            signal: controller.signal,
        });

        if (!response.ok) {
            const errorBody = await response.text().catch(() => "(no body)");
            console.error(
                `[auth] FastAPI sync failed — status: ${response.status}, body: ${errorBody}`
            );
            return null;
        }

        // Expected shape from FastAPI:
        // {
        //   accessToken : string   — your own signed JWT
        //   userId      : string   — MongoDB _id as hex string
        //   role        : string   — "Patient" | "Doctor" | "Admin"
        //   isNew       : boolean  — true if account was just created
        // }
        return await response.json();
    } catch (error) {
        if (error.name === "AbortError") {
            console.error("[auth] FastAPI sync timed out.");
        } else {
            console.error("[auth] FastAPI sync threw:", error);
        }
        return null;
    } finally {
        clearTimeout(timeoutId);
    }
}

// ---------------------------------------------------------------------------
// authOptions
// ---------------------------------------------------------------------------

export const authOptions = {
    // -----------------------------------------------------------------------
    // Providers
    // -----------------------------------------------------------------------
    providers: [
        GoogleProvider({
            clientId: process.env.GOOGLE_CLIENT_ID,
            clientSecret: process.env.GOOGLE_CLIENT_SECRET,
            authorization: {
                params: {
                    prompt: "consent",
                    access_type: "offline",   // request refresh_token
                    response_type: "code",
                },
            },
        }),
    ],

    // -----------------------------------------------------------------------
    // Callbacks
    // -----------------------------------------------------------------------
    callbacks: {
        /**
         * signIn
         * Runs first — validate the Google profile then sync with FastAPI.
         * Returning false cancels the sign-in; returning true (or a URL) allows it.
         * We attach backend data to `account` so the jwt() callback can pick it up.
         */
        async signIn({ account, profile }) {
            // Guard: only handle Google sign-ins
            if (account.provider !== "google") return false;

            // Require Google to have verified the email address.
            // We do NOT restrict to @gmail.com — Google Workspace accounts
            // (company emails verified by Google) are perfectly legitimate.
            if (!profile?.email_verified) {
                console.warn(`[auth] Unverified email rejected: ${profile?.email}`);
                return false;
            }

            const backendData = await syncUserWithBackend({
                idToken: account.id_token,
                email: profile.email,
                firstName: profile.given_name ?? "",
                lastName: profile.family_name ?? "",
                image: profile.picture ?? "",
            });

            if (!backendData) return false;   // backend unreachable or returned error

            // Stash backend data on `account` — NextAuth passes this object
            // by reference, so jwt() will see these new properties.
            account._backendData = backendData;

            return true;
        },

        /**
         * jwt
         * Runs after signIn on first login, then on every session access.
         * Build the long-lived JWT from Google tokens + backend data.
         */
        async jwt({ token, account }) {
            // `account` is only present on the initial sign-in
            if (account) {
                const { accessToken, userId, role } = account._backendData;

                token.backendAccessToken = accessToken;   // your FastAPI JWT
                token.userId = userId;        // MongoDB _id
                token.role = role;
                token.googleAccessToken = account.access_token;
                token.googleRefreshToken = account.refresh_token;
                token.googleIdToken = account.id_token;
                token.expiresAt = account.expires_at;  // Google token expiry (unix s)
            }

            // Token refresh: if the Google access token has expired, get a new one.
            // This keeps long-running sessions alive without forcing re-login.
            if (Date.now() / 1000 > (token.expiresAt ?? 0) - 60) {
                token = await refreshGoogleToken(token);
            }

            return token;
        },

        /**
         * session
         * Shapes what useSession() / getServerSession() returns to the app.
         * Never expose raw tokens here — only what the client legitimately needs.
         */
        async session({ session, token }) {
            session.user.userId = token.userId;
            session.user.role = token.role;
            session.backendAccessToken = token.backendAccessToken; // for calling FastAPI
            session.error = token.error ?? null;      // surface refresh errors
            return session;
        },
    },

    // -----------------------------------------------------------------------
    // Session
    // -----------------------------------------------------------------------
    session: {
        strategy: "jwt",
        maxAge: 30 * 24 * 60 * 60,   // 30 days
    },

    // -----------------------------------------------------------------------
    // Custom pages
    // -----------------------------------------------------------------------
    pages: {
        signIn: "/login",
        error: "/login",
    },

    secret: process.env.NEXTAUTH_SECRET,
};

// ---------------------------------------------------------------------------
// Helper: silently refresh the Google access token using the refresh token
// ---------------------------------------------------------------------------

async function refreshGoogleToken(token) {
    if (!token.googleRefreshToken) {
        console.warn("[auth] No refresh token available — cannot refresh.");
        return { ...token, error: "RefreshTokenMissing" };
    }

    try {
        const response = await fetch("https://oauth2.googleapis.com/token", {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: new URLSearchParams({
                client_id: process.env.GOOGLE_CLIENT_ID,
                client_secret: process.env.GOOGLE_CLIENT_SECRET,
                grant_type: "refresh_token",
                refresh_token: token.googleRefreshToken,
            }),
        });

        const refreshed = await response.json();

        if (!response.ok) {
            console.error("[auth] Token refresh failed:", refreshed);
            return { ...token, error: "RefreshAccessTokenError" };
        }

        return {
            ...token,
            googleAccessToken: refreshed.access_token,
            expiresAt: Math.floor(Date.now() / 1000) + refreshed.expires_in,
            // Google only rotates the refresh token occasionally; keep the old one if not returned
            googleRefreshToken: refreshed.refresh_token ?? token.googleRefreshToken,
            error: null,
        };
    } catch (error) {
        console.error("[auth] Token refresh threw:", error);
        return { ...token, error: "RefreshAccessTokenError" };
    }
}