import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // No hard API calls at build time — all data fetching is client-side.
  // standalone: schlankes, selbstständiges Bundle für das Produktions-Docker-Image.
  output: "standalone",
};

export default nextConfig;
