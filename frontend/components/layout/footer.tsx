
import React from "react";
import Link from "next/link";

interface FooterProps {
  children?: React.ReactNode;
}

export function Footer({ children }: FooterProps) {
  return (
    <footer className="mt-12 border-t border-gray-200 bg-white px-4 py-8">
      <div className="mx-auto max-w-7xl">
        <div className="flex flex-col items-center justify-between gap-4 sm:flex-row">
          <Link href="/" className="text-lg font-bold text-brand-700">
            Krowdly
          </Link>

          <p className="text-sm text-gray-500">
            © {new Date().getFullYear()} Krowdly. All rights reserved.
          </p>
        </div>

        {children}
      </div>
    </footer>
  );
}
