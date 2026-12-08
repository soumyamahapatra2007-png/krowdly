import type { Metadata } from "next";
import "./globals.css";
import "leaflet/dist/leaflet.css";

export const metadata: Metadata = {
  metadataBase: new URL("https://soumyamahapatra2007-png.github.io/krowdly/"),
  title: "Krowdly",
  description: "Know the crowd. Plan your visit.",
  verification: {
    google: "Nwq7VG69ZOR2Fi_f4ryU82hjRbUUvppPu1RbBfjoUUo",
  },
  alternates: {
    canonical: "/",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-scroll-behavior="smooth">
      <body className="min-h-screen flex flex-col antialiased">
        {children}
      </body>
    </html>
  );
}
