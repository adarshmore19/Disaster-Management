import type { Metadata } from "next";
import { GeistMono } from "geist/font/mono";
import { GeistSans } from "geist/font/sans";
import type { ReactNode } from "react";
import { OpsSessionProvider } from "@/components/OpsSessionProvider";
import { ThemeProvider } from "@/components/ThemeProvider";
import { BRAND_CONFIG } from "@/lib/brand";
import "./globals.css";

export const metadata: Metadata = {
  title: `${BRAND_CONFIG.platformName} · ${BRAND_CONFIG.deploymentName}`,
  description: `${BRAND_CONFIG.tagline} — National multi-hazard visibility across India and the Chandrapur district flood digital twin pilot.`,
  icons: {
    icon: [{ url: "/favicon.png", sizes: "150x150", type: "image/png" }],
    shortcut: "/favicon.png",
    apple: "/favicon.png",
  },
};

const THEME_INIT_SCRIPT = `(function(){try{var k="flood-console-theme";var p=localStorage.getItem(k);var d=p==="dark"||(p!=="light"&&window.matchMedia("(prefers-color-scheme: dark)").matches);if(d){document.documentElement.classList.add("dark");document.documentElement.style.colorScheme="dark";}else{document.documentElement.classList.remove("dark");document.documentElement.style.colorScheme="light";}}catch(e){}})();`;

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${GeistSans.variable} ${GeistMono.variable}`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="min-h-screen bg-canvas text-ink antialiased">
        <ThemeProvider>
          <OpsSessionProvider>{children}</OpsSessionProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
