import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "BhashaGauntlet — Expressive TTS Stress-Test Arena",
  description: "Side-by-side multilingual stress-test harness for expressive Indian-language voice models.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#0c0e14] text-slate-100 antialiased">
        {children}
      </body>
    </html>
  );
}
