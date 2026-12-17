import type { NextConfig } from "next";

// In the free "demo" deployment the browser talks to the SAME site (/api/...), and Next forwards those requests to the
// backend. Same site = the login cookies work (SameSite=Lax) without any third-party-cookie trick.
const backend = process.env.BACKEND_URL; // e.g. https://agentsights-api.onrender.com  (empty = local dev, no proxy)

const nextConfig: NextConfig = {
  // Django URLs end with "/": do not let Next redirect /api/users/login/ to /api/users/login.
  skipTrailingSlashRedirect: true,
  async rewrites() {
    // `:path(.*)` (not `:path*`) keeps the trailing slash: with `:path*` Next forwards /api/users/login/ as
    // /api/users/login, Django answers with a redirect back to the slash URL, and the browser loops (ERR_TOO_MANY_REDIRECTS).
    return backend ? [{ source: "/api/:path(.*)", destination: `${backend}/api/:path` }] : [];
  },
};

export default nextConfig;
