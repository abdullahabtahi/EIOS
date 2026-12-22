import type { Metadata } from "next";
import { LandingPage } from "@/components/landing/LandingPage";
import { SITE_URL } from "@/components/landing/assets";

const title = "EIOS: a governed intelligence layer, built in the field";
const description =
  "A hackathon case study in forward-deployed engineering: an AML, partner and executive intelligence system for financial services, with every figure traced, every action signed and every result measured against planted truth.";

export const metadata: Metadata = {
  title,
  description,
  openGraph: {
    type: "website",
    url: SITE_URL,
    siteName: "EIOS",
    title,
    description,
    images: [
      {
        url: `${SITE_URL}landing/link-preview.png`,
        width: 1200,
        height: 630,
        type: "image/png",
        alt: "The five layers of EIOS drawn as an exploded stack, beside the title: a governed intelligence layer, built in the field.",
      },
    ],
  },
  twitter: { card: "summary_large_image" },
};

export default function Page() {
  return <LandingPage />;
}
