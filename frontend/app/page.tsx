import Link from "next/link";
import {
  ArrowRight,
  Clock3,
  LocateFixed,
  MapPin,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { Header } from "../components/layout/header";
import { Footer } from "../components/layout/footer";
import { Card } from "../components/ui/card";
import { categories } from "../lib/data";
import { InteractiveGlobe } from "../components/visuals/InteractiveGlobe";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-brand-50">
      <Header title="Krowdly" />

      <main className="mx-auto max-w-7xl px-4 py-8 sm:py-12">
        <section className="hero-grid relative isolate mb-16 overflow-hidden rounded-[2rem] bg-gradient-to-br from-brand-800 via-brand-700 to-cyan-500 px-6 py-14 text-white shadow-2xl shadow-brand-600/20 sm:px-10 md:px-14 md:py-20">
          <div
            aria-hidden="true"
            className="absolute -right-20 -top-24 h-72 w-72 rounded-full bg-cyan-300/30 blur-3xl animate-crowdcheck-float"
          />
          <div
            aria-hidden="true"
            className="absolute -bottom-28 left-1/3 h-72 w-72 rounded-full bg-blue-300/20 blur-3xl animate-crowdcheck-float"
            style={{ animationDelay: "1.2s" }}
          />

          <div className="relative grid items-center gap-12 lg:grid-cols-[1.1fr_0.9fr]">
            <div className="animate-crowdcheck-fade-up">
              <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-sm text-blue-50 backdrop-blur">
                <Sparkles className="h-4 w-4 text-cyan-200" />
                Local clarity, right on time
              </div>

              <h1 className="max-w-3xl text-5xl font-bold tracking-tight sm:text-6xl lg:text-7xl">
                Know the crowd.
                <span className="block text-cyan-100">Plan your visit.</span>
              </h1>

              <p className="mt-6 max-w-xl text-lg leading-relaxed text-blue-50 sm:text-xl">
                Find nearby businesses, understand how busy they are, and make
                a better decision before you leave home.
              </p>

              <div className="mt-8 flex flex-wrap gap-3">
                <Link
                  href="/dashboard"
                  className="group inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 font-semibold text-brand-700 shadow-lg shadow-brand-900/20 transition hover:-translate-y-0.5 hover:shadow-xl"
                >
                  Explore nearby places
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                </Link>
                <Link
                  href="/auth"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/40 bg-white/10 px-5 py-3 font-semibold text-white backdrop-blur transition hover:bg-white/20"
                >
                  Create an account
                </Link>
              </div>

              <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm text-blue-100">
                <span className="inline-flex items-center gap-2">
                  <MapPin className="h-4 w-4 text-cyan-200" />
                  Location-aware discovery
                </span>
                <span className="inline-flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-cyan-200" />
                  Owner-controlled data
                </span>
              </div>
            </div>

            <div
              className="relative mx-auto w-full max-w-md animate-crowdcheck-fade-up"
              style={{ animationDelay: "180ms" }}
            >
              <div className="absolute -inset-4 rounded-[2rem] bg-cyan-200/20 blur-2xl" />
              <div className="crowdcheck-scan-frame relative rounded-3xl border border-white/30 bg-white/95 p-5 text-slate-900 shadow-2xl shadow-blue-950/30 backdrop-blur">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.2em] text-brand-500">
                      Nearby now
                    </p>
                    <h2 className="mt-1 text-xl font-bold">Your local pulse</h2>
                  </div>
                  <span className="animate-crowdcheck-pulse inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700">
                    <span className="crowdcheck-live-dot h-2 w-2 rounded-full bg-emerald-500" />
                    Live view
                  </span>
                </div>

                <InteractiveGlobe />

                <div className="crowdcheck-radius-card mt-5 rounded-2xl bg-gradient-to-br from-blue-50 to-cyan-50 p-4">
                  <div className="flex items-end justify-between">
                    <div>
                      <p className="crowdcheck-radius-label text-sm text-slate-500">
                        Search radius
                      </p>
                      <p className="crowdcheck-radius-value mt-1 text-3xl font-bold text-brand-800">
                        15 km
                      </p>
                    </div>
                    <div className="rounded-xl bg-white p-3 text-brand-600 shadow-sm">
                      <LocateFixed className="h-6 w-6" />
                    </div>
                  </div>
                  <div className="mt-4 h-2 overflow-hidden rounded-full bg-blue-100">
                    <div className="h-full w-2/3 rounded-full bg-gradient-to-r from-brand-600 to-cyan-400" />
                  </div>
                </div>

                <div className="mt-5 space-y-3">
                  {[
                    ["Sample · Bhubaneswar Cafe", "Moderate", "bg-amber-400", "12 min"],
                    ["Sample · Saheed Nagar Salon", "Low", "bg-emerald-500", "5 min"],
                    ["Sample · Patia Fitness Studio", "Busy", "bg-orange-500", "20 min"],
                  ].map(([name, level, color, wait], index) => (
                    <div key={name} className="crowdcheck-count flex items-center gap-3" style={{ animationDelay: `${index * 100}ms` }}>
                      <span className={`h-2.5 w-2.5 rounded-full ${color}`} />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold text-slate-700">
                          {name}
                        </p>
                        <p className="text-xs text-slate-500">{level} crowd</p>
                      </div>
                      <span className="text-xs font-semibold text-brand-600">
                        {wait}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="mb-16">
          <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-brand-500">
                Explore by category
              </p>
              <h2 className="mt-2 text-3xl font-bold tracking-tight text-brand-800">
                Find your kind of place.
              </h2>
            </div>
            <Link
              href="/dashboard"
              className="group inline-flex items-center gap-2 text-sm font-semibold text-brand-600 transition hover:text-brand-800"
            >
              View nearby places
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </Link>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {categories.map((cat) => {
            const Icon = cat.icon;

            return (
              <Link
                key={cat.id}
                href="/dashboard"
                className="group relative flex items-center gap-4 overflow-hidden rounded-2xl border border-border bg-white p-5 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-brand-400 hover:shadow-xl"
              >
                <div className="absolute -right-8 -top-8 h-24 w-24 rounded-full bg-brand-100 opacity-60 transition-transform duration-500 group-hover:scale-150" />
                <span className="relative rounded-xl bg-brand-50 p-3 text-brand-600 transition-colors group-hover:bg-brand-600 group-hover:text-white">
                  <Icon className="h-6 w-6" />
                </span>
                <span className="relative min-w-0 flex-1">
                  <span className="block font-semibold text-brand-800">
                    {cat.name}
                  </span>
                  <span className="mt-1 block text-sm text-brand-500">
                    {cat.count} places to explore
                  </span>
                </span>
                <ArrowRight className="relative h-5 w-5 text-brand-400 transition-transform group-hover:translate-x-1" />
              </Link>
            );
          })}
          </div>
        </section>

        <section className="mb-16">
          <div className="mx-auto mb-8 max-w-2xl text-center">
            <p className="text-sm font-semibold uppercase tracking-[0.2em] text-brand-500">
              Simple by design
            </p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-brand-800">
              From discovery to decision in seconds.
            </h2>
          </div>

          <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
            {[
              [LocateFixed, "Choose your area", "Use your location or enter a place manually."],
              [Users, "See the crowd", "Compare occupancy, wait times, and nearby options."],
              [Clock3, "Plan the moment", "Pick a calmer time before you head out."],
            ].map(([Icon, title, description], index) => {
              const StepIcon = Icon as typeof LocateFixed;

              return (
                <Card
                  key={title as string}
                  className="crowdcheck-reveal group relative overflow-hidden border-transparent bg-white p-6 hover:border-brand-100 hover:shadow-xl"
                  style={{ animationDelay: `${index * 120}ms` }}
                >
                  <span className="absolute right-5 top-4 text-5xl font-bold text-brand-50 transition-colors group-hover:text-brand-100">
                    0{index + 1}
                  </span>
                  <span className="relative inline-flex rounded-2xl bg-gradient-to-br from-brand-600 to-cyan-500 p-3 text-white shadow-lg shadow-brand-500/20">
                    <StepIcon className="h-6 w-6" />
                  </span>
                  <h3 className="mt-6 text-lg font-semibold text-brand-800">
                    {title as string}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-brand-500">
                    {description as string}
                  </p>
                </Card>
              );
            })}
          </div>
        </section>

        <section className="relative mb-4 overflow-hidden rounded-3xl border border-brand-100 bg-white p-8 shadow-sm sm:p-10">
          <div className="absolute -right-16 -top-16 h-48 w-48 rounded-full bg-brand-100/70 blur-2xl" />
          <div className="relative flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-brand-500">
                Ready when you are
              </p>
              <h2 className="mt-2 text-2xl font-bold text-brand-800 sm:text-3xl">
                Make your next visit a little smarter.
              </h2>
              <p className="mt-2 max-w-xl text-sm leading-relaxed text-brand-500">
                Explore nearby places as a customer or publish your own
                business profile as an owner.
              </p>
            </div>
            <Link
              href="/dashboard"
              className="group inline-flex shrink-0 items-center gap-2 rounded-xl bg-brand-600 px-5 py-3 font-semibold text-white shadow-lg shadow-brand-500/20 transition hover:-translate-y-0.5 hover:bg-brand-700 hover:shadow-xl"
            >
              Start exploring
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </Link>
          </div>
        </section>
      </main>

      <Footer>
        <div className="pt-4 text-center text-sm text-brand-400">
          <Link href="/">
            Krowdly
          </Link>
        </div>
      </Footer>
    </div>
  );
}
