import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  transpilePackages: ["@flood-console/shared-types"],
};

export default nextConfig;

