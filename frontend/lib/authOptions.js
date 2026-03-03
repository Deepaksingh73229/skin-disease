import GoogleProvider from "next-auth/providers/google";
import { connectDB } from '@/lib/db';
import { User } from '@/models/User';
import { Profile } from '@/models/Profile';

export const authOptions = {
    providers: [
        GoogleProvider({
            clientId: process.env.GOOGLE_ID,
            clientSecret: process.env.GOOGLE_SECRET,
            authorization: {
                params: {
                    prompt: "consent",
                    access_type: "offline",
                    response_type: "code"
                }
            }
        })
    ],

    callbacks: {
        async signIn({ account, profile }) {
            console.log("Profile: ", profile)

            try {
                await connectDB();
                const userExist = await User.findOne({ email: profile.email })

                if (!userExist) {
                    const userDetails = await User.create({
                        email: profile.email,
                        image: profile.picture,
                        firstName: profile.given_name,
                        lastName: profile.family_name,
                    })

                    await Profile.create({
                        userId: userDetails._id
                    })
                }
            }
            catch (error) {
                console.error("Failed to register user data to database! ", error)
                return false;
            }

            if (account.provider === "google") {
                return profile.email_verified && profile.email.endsWith("@gmail.com")
            }

            return true
        },

        async jwt({ token, user, account }) {
            // Initial sign in - add user ID to token
            if (user) {
                try {
                    await connectDB();
                    const dbUser = await User.findOne({ email: user.email });
                    
                    if (dbUser) {
                        token.id = dbUser._id.toString();
                    }
                } catch (error) {
                    console.error("Error in JWT callback:", error);
                }
            }
            return token;
        },

        async session({ session, token }) {
            // Add user ID from token to session
            if (token?.id) {
                session.user.id = token.id;
            } else {
                // Fallback: query database if token doesn't have ID
                try {
                    await connectDB();
                    const sessionUser = await User.findOne({ email: session.user.email });
                    if (sessionUser) {
                        session.user.id = sessionUser._id.toString();
                    }
                } catch (error) {
                    console.error("Error in session callback:", error);
                }
            }
            return session;
        }
    },

    session: {
        strategy: "jwt", // for better performance
        maxAge: 30 * 24 * 60 * 60
    },

    pages: {
        signIn: "/login",
        error: "/login"
    },

    secret: process.env.NEXTAUTH_SECRET
}