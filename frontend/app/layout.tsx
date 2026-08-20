import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LanguageMaster",
  description: "A free, voice-first AI language buddy",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
