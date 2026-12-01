import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Desicord — Your server, your vibe",
  description: "A Pakistani Discord bot for communities. Configure, customize and manage Desicord from one dashboard.",
  applicationName: "Desicord",
  metadataBase: new URL("https://desicord.unaux.com")
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
