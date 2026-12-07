
"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { clearSession, useAuthSession } from "../../lib/auth";

type ThemeChoice = "default" | "light" | "dark";

const THEME_STORAGE_KEY = "krowdly-theme";
const LEGACY_THEME_STORAGE_KEY = "crowdcheck-theme";

function isThemeChoice(value: string | null): value is ThemeChoice {
  return value === "default" || value === "light" || value === "dark";
}

interface HeaderProps {
  title?: string;
  onSearch?: (query: string) => void;
}

export function Header({
  title = "Krowdly",
  onSearch,
}: HeaderProps) {
  const [query, setQuery] = useState("");
  const themeSelectRef = useRef<HTMLSelectElement>(null);
  const session = useAuthSession();

  useEffect(() => {
    const storedTheme =
      window.localStorage.getItem(THEME_STORAGE_KEY) ??
      window.localStorage.getItem(LEGACY_THEME_STORAGE_KEY);
    const nextTheme = isThemeChoice(storedTheme) ? storedTheme : "default";
    document.documentElement.dataset.theme = nextTheme;
    if (themeSelectRef.current) {
      themeSelectRef.current.value = nextTheme;
    }
  }, []);

  function handleThemeChange(value: string) {
    if (!isThemeChoice(value)) {
      return;
    }

    window.localStorage.setItem(THEME_STORAGE_KEY, value);
    document.documentElement.dataset.theme = value;
  }

  function handleSearch(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    onSearch?.(query);
  }

  return (
    <header className="sticky top-0 z-40 border-b border-gray-200 bg-white shadow-sm">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4">
        <Link
          href="/"
          className="bg-gradient-to-r from-brand-700 to-cyan-500 bg-clip-text text-2xl font-bold text-transparent transition-opacity hover:opacity-80"
        >
          {title}
        </Link>

        <form onSubmit={handleSearch} className="flex max-w-md flex-1 gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search businesses..."
            className="min-w-0 flex-1 rounded-lg border border-gray-300 bg-brand-50/40 px-3 py-2 text-sm outline-none transition focus:border-brand-600 focus:ring-4 focus:ring-brand-100"
          />
          <button
            type="submit"
            className="rounded-lg bg-brand-600 px-4 py-2 text-white shadow-sm transition hover:-translate-y-0.5 hover:bg-brand-700 hover:shadow-md active:translate-y-0"
            aria-label="Search"
          >
            <Search size={18} />
          </button>
        </form>

        <label className="flex items-center gap-2 text-sm text-brand-500">
          <span className="sr-only">Theme</span>
          <select
            ref={themeSelectRef}
            defaultValue="default"
            onChange={(event) => handleThemeChange(event.target.value)}
            aria-label="Theme"
            className="rounded-lg border border-gray-300 bg-white px-2 py-2 text-sm text-brand-700 outline-none transition focus:border-brand-600 focus:ring-4 focus:ring-brand-100"
          >
            <option value="default">Default theme</option>
            <option value="light">Light theme</option>
            <option value="dark">Dark theme</option>
          </select>
        </label>

        <Link
          href="/dashboard"
          className="hidden text-sm font-medium text-brand-700 transition-colors hover:text-brand-500 sm:block"
        >
          Explore
        </Link>

        {session ? (
          <div className="flex items-center gap-3 text-sm">
            <Link
              href={
                session.user.role === "business_owner"
                  ? "/owner/dashboard"
                  : "/dashboard"
              }
              className="font-medium text-brand-700 transition-colors hover:text-brand-500"
            >
              Account
            </Link>
            <button
              type="button"
              onClick={clearSession}
              className="text-brand-500 transition-colors hover:text-brand-700"
            >
              Sign out
            </button>
          </div>
        ) : (
          <Link
            href="/auth"
            className="text-sm font-medium text-brand-700 transition-colors hover:text-brand-500"
          >
            Sign in
          </Link>
        )}
      </div>
    </header>
  );
}
