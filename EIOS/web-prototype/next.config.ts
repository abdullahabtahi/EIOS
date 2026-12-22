import type { NextConfig } from "next";

/** The GitHub Pages build (.github/workflows/pages.yml): a static export of the landing page alone, served under /EIOS. */
const pagesBuild = process.env.EIOS_PAGES_BUILD === '1';

const nextConfig: NextConfig = {
  output: pagesBuild ? 'export' : 'standalone',
  basePath: process.env.NEXT_PUBLIC_BASE_PATH || undefined,
  typescript: {
    ignoreBuildErrors: true,
  },
  compress: true,
  poweredByHeader: false,
  experimental: {
    optimizePackageImports: ['lucide-react', '@radix-ui/react-slot'],
  },
  allowedDevOrigins: [
    '127.0.0.1',
    'localhost',
    '127.0.0.1:3000',
    'localhost:3000',
    '127.0.0.1:3012',
    'localhost:3012',
    '*.testsprite.net',
  ],
  // A static export has no server to set headers.
  headers: pagesBuild ? undefined : async () => {
    return [
      {
        // Landing rasters sit in public/, which Next serves with max-age=0. The page asks for them with a
        // ?v= version (components/landing/assets.ts), so a change ships under a new URL and these can be immutable.
        source: '/landing/:path*',
        headers: [
          {
            key: 'Cache-Control',
            value: 'public, max-age=31536000, immutable',
          },
        ],
      },
      {
        source: '/api/cockpit/geo/reference',
        headers: [
          {
            key: 'Cache-Control',
            value: 'public, max-age=60, s-maxage=300, stale-while-revalidate=86400',
          },
        ],
      },
    ];
  },
};

export default nextConfig;
