import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import Providers from "./providers";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "NetMind AI | AI-Powered Network Troubleshooting Assistant",
  description: "NetMind AI is a production-grade AI platform designed to ingest, parse, and diagnose Cisco configs, Linux outputs, packet captures, and routing states with expert level precision.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full dark`}
    >
      <body className="h-full bg-slate-950 text-slate-100 antialiased selection:bg-teal-500/30">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
