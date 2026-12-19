/** @type {import('next').NextConfig} */
const nextConfig = {
  // Production: a static export (out/) that the backend serves itself, so the
  // pages, API and WebSocket share one origin. `npm run dev` is unaffected.
  output: "export",
  trailingSlash: true,
};

export default nextConfig;
