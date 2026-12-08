import type { NextConfig } from "next";

// Where the FastAPI server lives. The browser only sees the Next origin;
// everything under /api is rewritten to FastAPI.
const API_ORIGIN = process.env.API_ORIGIN ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  devIndicators: false,
  turbopack: { root: __dirname },
  async rewrites() {
    return {
      // afterFiles: a real route handler under app/api/* would win, the rest
      // of /api goes to FastAPI. There must never be a route handler here.
      afterFiles: [{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }],
    };
  },
};

export default nextConfig;
