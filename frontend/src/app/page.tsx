import Link from "next/link";
import {
  Sparkles,
  ArrowRight,
  Play,
  AudioLines,
  ShieldCheck,
  TrendingUp,
  Menu,
  Phone,
  CheckCircle2,
  BarChart3,
  LayoutDashboard,
  FileBarChart,
  Users,
  Building2,
  Settings,
  ChevronDown,
} from "lucide-react";

/* ---------- small helpers ---------- */

function Logo({ size = "h-10 w-10" }: { size?: string }) {
  return (
    <span
      className={`relative inline-flex ${size} shrink-0 items-center justify-center overflow-hidden rounded-[12px] bg-gradient-to-br from-[#5b8def] via-[#7c5cfc] to-[#a855f7] shadow-[0_8px_22px_-8px_rgba(124,92,252,0.8)]`}
    >
      <span className="absolute inset-0 bg-[linear-gradient(135deg,rgba(255,255,255,0.35),transparent_55%)]" />
      <span className="relative flex items-end gap-[3px]">
        <span className="w-[3px] rounded-full bg-white/90" style={{ height: "9px" }} />
        <span className="w-[3px] rounded-full bg-white" style={{ height: "15px" }} />
        <span className="w-[3px] rounded-full bg-white" style={{ height: "20px" }} />
        <span className="w-[3px] rounded-full bg-white" style={{ height: "13px" }} />
        <span className="w-[3px] rounded-full bg-white/90" style={{ height: "7px" }} />
      </span>
    </span>
  );
}

function Wordmark() {
  return (
    <span className="inline-flex items-center gap-2.5">
      <Logo />
      <span className="text-[20px] font-semibold tracking-[-0.02em] text-white">
        Agent
        <span className="bg-gradient-to-r from-[#6ea8fe] to-[#a855f7] bg-clip-text text-transparent">
          Sights
        </span>
      </span>
    </span>
  );
}

/* ---------- page ---------- */

export default function LandingPage() {
  return (
    <div className="min-h-screen overflow-x-hidden bg-[#070B1A] text-white">
      <style>{`
        @keyframes hero-float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-12px)} }
        @keyframes glow-pulse { 0%,100%{opacity:.55} 50%{opacity:.95} }
        .hero-float { animation: hero-float 7s ease-in-out infinite; }
        .glow-pulse { animation: glow-pulse 6s ease-in-out infinite; }
        .dash-tilt { transform: perspective(1600px) rotateY(-14deg) rotateX(4deg) rotateZ(-1.2deg); }
        @media (max-width: 1023px) { .dash-tilt { transform: none; } }
        @media (prefers-reduced-motion: reduce) {
          .hero-float, .glow-pulse { animation: none !important; }
        }
      `}</style>

      {/* ===================== NAVBAR ===================== */}
      <header className="fixed inset-x-0 top-0 z-50 border-b border-white/[0.06] bg-[#070B1A]/70 backdrop-blur-xl">
        <nav className="mx-auto flex h-[74px] max-w-[1320px] items-center justify-between px-5 sm:px-8">
          <Link href="/" aria-label="AgentSights home" className="shrink-0">
            <Wordmark />
          </Link>

          <div className="hidden items-center gap-9 lg:flex">
            {[
              { label: "Home", href: "#home", active: true },
              { label: "Features", href: "#features" },
              { label: "Benefits", href: "#benefits" },
              { label: "About", href: "#about" },
              { label: "Contact", href: "#contact" },
            ].map((item) => (
              <Link
                key={item.label}
                href={item.href}
                className={`relative text-[15px] font-medium transition-colors ${
                  item.active ? "text-white" : "text-slate-400 hover:text-white"
                }`}
              >
                {item.label}
                {item.active && (
                  <span className="absolute -bottom-[26px] left-0 right-0 h-[2px] rounded-full bg-gradient-to-r from-[#6ea8fe] to-[#a855f7]" />
                )}
              </Link>
            ))}
          </div>

          <div className="hidden items-center gap-3 lg:flex">
            <Link
              href="/login"
              className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-[#7c5cfc] to-[#635bff] px-5 py-2.5 text-[14px] font-medium text-white shadow-[0_8px_22px_-8px_rgba(124,92,252,0.9)] transition-all hover:brightness-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070B1A]"
            >
              <Users className="h-4 w-4" strokeWidth={2} />
              Login
            </Link>
          </div>

          <button
            aria-label="Open menu"
            className="rounded-lg p-2 text-slate-300 transition-colors hover:bg-white/5 hover:text-white lg:hidden"
          >
            <Menu className="h-6 w-6" />
          </button>
        </nav>
      </header>

      <main>
        {/* ===================== HERO ===================== */}
        <section id="home" className="relative overflow-hidden pt-[74px]">
          {/* ambient glow */}
          <div aria-hidden="true" className="pointer-events-none absolute inset-0">
            <div className="glow-pulse absolute -right-40 -top-32 h-[620px] w-[620px] rounded-full bg-[#635bff]/30 blur-[140px]" />
            <div className="absolute -left-40 top-24 h-[420px] w-[420px] rounded-full bg-[#3b82f6]/15 blur-[140px]" />
            <div className="absolute bottom-0 left-1/3 h-[300px] w-[600px] rounded-full bg-[#a855f7]/10 blur-[130px]" />
          </div>

          {/* flowing wave lines */}
          <svg
            aria-hidden="true"
            className="pointer-events-none absolute bottom-0 left-0 h-[360px] w-full opacity-70"
            viewBox="0 0 1440 360"
            fill="none"
            preserveAspectRatio="none"
          >
            <defs>
              <linearGradient id="waveline" x1="0" y1="0" x2="1440" y2="0">
                <stop stopColor="#3b82f6" stopOpacity="0" />
                <stop offset="0.45" stopColor="#635bff" stopOpacity="0.55" />
                <stop offset="1" stopColor="#22d3ee" stopOpacity="0" />
              </linearGradient>
            </defs>
            <path d="M0 250 C 260 160, 520 320, 780 220 S 1180 140, 1440 210" stroke="url(#waveline)" strokeWidth="1.4" />
            <path d="M0 290 C 260 200, 520 360, 780 260 S 1180 180, 1440 250" stroke="url(#waveline)" strokeWidth="1.2" opacity="0.8" />
            <path d="M0 330 C 260 240, 520 400, 780 300 S 1180 220, 1440 290" stroke="url(#waveline)" strokeWidth="1" opacity="0.6" />
          </svg>

          <div className="relative mx-auto grid max-w-[1320px] items-center gap-14 px-5 pb-16 pt-12 sm:px-8 lg:grid-cols-[0.92fr_1.08fr] lg:gap-8 lg:pb-24 lg:pt-16">
            {/* -------- left copy -------- */}
            <div className="relative z-10">
              <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.05] px-4 py-2 text-[12.5px] font-medium text-slate-200 backdrop-blur-md">
                <Sparkles className="h-4 w-4 text-[#8ea2ff]" />
                AI-Powered Call Analytics
              </span>

              <h1 className="mt-6 text-[42px] font-bold leading-[1.04] tracking-[-0.035em] text-white sm:text-[54px] lg:text-[62px]">
                Turn Every Call
                <br />
                Into{" "}
                <span className="bg-gradient-to-r from-[#5b9bf8] via-[#7c7cf8] to-[#a855f7] bg-clip-text text-transparent">
                  Actionable Insights
                </span>
              </h1>

              <p className="mt-6 max-w-[34rem] text-[16px] leading-[1.7] text-slate-400 sm:text-[17px]">
                Transcribe, analyze, and coach your support calls with the power of
                AI. Improve performance, ensure quality, and deliver better customer
                experiences.
              </p>

              <div className="mt-9 flex flex-wrap items-center gap-4">
                <Link
                  href="/login"
                  className="group inline-flex items-center gap-2.5 rounded-xl bg-gradient-to-r from-[#7c5cfc] to-[#635bff] px-7 py-3.5 text-[15px] font-semibold text-white shadow-[0_14px_34px_-12px_rgba(124,92,252,0.95)] transition-all hover:brightness-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070B1A]"
                >
                  Get Started
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
                </Link>
                <Link
                  href="#product"
                  className="inline-flex items-center gap-2.5 rounded-xl border border-[#7c5cfc]/40 bg-white/[0.03] px-6 py-3.5 text-[15px] font-medium text-slate-200 transition-colors hover:border-[#7c5cfc]/70 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070B1A]"
                >
                  <span className="grid h-6 w-6 place-items-center rounded-full border border-[#7c5cfc]/50">
                    <Play className="h-3 w-3 fill-current" />
                  </span>
                  Learn More
                </Link>
              </div>
            </div>

            {/* -------- right dashboard mockup -------- */}
            <div className="relative z-10 lg:pl-4">
              <div className="hero-float">
                <div className="dash-tilt relative">
                  {/* glow behind panel */}
                  <div
                    aria-hidden="true"
                    className="absolute -inset-6 rounded-[32px] bg-[#635bff]/25 blur-[60px]"
                  />

                  {/* panel frame */}
                  <div className="relative rounded-[22px] border border-white/10 bg-[#0A0F1F] p-2 shadow-[0_40px_90px_-30px_rgba(0,0,0,0.9)]">
                    <div className="flex overflow-hidden rounded-[16px]">
                      {/* ---- sidebar ---- */}
                      <div className="hidden w-[150px] shrink-0 flex-col bg-[#0B1020] px-3 py-4 sm:flex">
                        <div className="flex items-center gap-2 px-1">
                          <span className="relative inline-flex h-6 w-6 items-center justify-center rounded-[7px] bg-gradient-to-br from-[#5b8def] to-[#a855f7]">
                            <span className="flex items-end gap-[2px]">
                              <span className="w-[2px] rounded-full bg-white" style={{ height: "5px" }} />
                              <span className="w-[2px] rounded-full bg-white" style={{ height: "9px" }} />
                              <span className="w-[2px] rounded-full bg-white" style={{ height: "12px" }} />
                              <span className="w-[2px] rounded-full bg-white" style={{ height: "7px" }} />
                            </span>
                          </span>
                          <span className="text-[11px] font-semibold text-white">AgentSights</span>
                        </div>

                        <div className="mt-5 space-y-1">
                          <div className="flex items-center gap-2 rounded-md bg-gradient-to-r from-[#7c5cfc] to-[#635bff] px-2.5 py-2 text-[10.5px] font-medium text-white">
                            <LayoutDashboard className="h-3.5 w-3.5" />
                            Dashboard
                          </div>
                          {[
                            { icon: Phone, label: "Calls" },
                            { icon: FileBarChart, label: "Reports" },
                            { icon: Users, label: "Users" },
                            { icon: Building2, label: "Companies" },
                            { icon: Settings, label: "Settings" },
                          ].map(({ icon: Icon, label }) => (
                            <div
                              key={label}
                              className="flex items-center gap-2 rounded-md px-2.5 py-2 text-[10.5px] text-slate-400"
                            >
                              <Icon className="h-3.5 w-3.5" />
                              {label}
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* ---- main panel (light) ---- */}
                      <div className="flex-1 bg-[#F6F8FC] p-3.5 sm:p-4">
                        <div className="flex items-center justify-between">
                          <h3 className="text-[15px] font-bold text-slate-800">
                            Dashboard
                          </h3>
                          <span className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-[9.5px] font-medium text-slate-500">
                            Last 30 days
                            <ChevronDown className="h-3 w-3" />
                          </span>
                        </div>

                        {/* KPI cards */}
                        <div className="mt-3 grid grid-cols-3 gap-2.5">
                          {[
                            { icon: Phone, tint: "text-[#3b82f6]", bg: "bg-[#e8f1ff]", value: "2,847", label: "Total Calls", trend: "12%" },
                            { icon: CheckCircle2, tint: "text-[#16a34a]", bg: "bg-[#e6f9ee]", value: "92%", label: "QA Score", trend: "5%" },
                            { icon: BarChart3, tint: "text-[#7c5cfc]", bg: "bg-[#efeaff]", value: "4.7/5", label: "CSAT", trend: "8%" },
                          ].map((kpi) => (
                            <div
                              key={kpi.label}
                              className="rounded-lg border border-slate-100 bg-white p-2.5 shadow-sm"
                            >
                              <span className={`grid h-6 w-6 place-items-center rounded-md ${kpi.bg}`}>
                                <kpi.icon className={`h-3.5 w-3.5 ${kpi.tint}`} />
                              </span>
                              <p className="mt-1.5 text-[15px] font-bold text-slate-800">
                                {kpi.value}
                              </p>
                              <div className="flex items-center justify-between">
                                <p className="text-[8.5px] text-slate-400">{kpi.label}</p>
                                <p className="text-[8.5px] font-medium text-emerald-500">
                                  ↑{kpi.trend}
                                </p>
                              </div>
                            </div>
                          ))}
                        </div>

                        {/* charts */}
                        <div className="mt-3 grid grid-cols-2 gap-2.5">
                          {/* performance trend */}
                          <div className="rounded-lg border border-slate-100 bg-white p-2.5 shadow-sm">
                            <p className="text-[9.5px] font-semibold text-slate-700">
                              Performance Trend
                            </p>
                            <div className="relative mt-1">
                              <svg viewBox="0 0 200 90" className="h-[70px] w-full" fill="none">
                                <defs>
                                  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
                                    <stop stopColor="#7c5cfc" stopOpacity="0.28" />
                                    <stop offset="1" stopColor="#7c5cfc" stopOpacity="0" />
                                  </linearGradient>
                                </defs>
                                <path
                                  d="M0 70 C 25 62, 45 55, 70 60 S 110 40, 140 44 S 175 26, 200 30 L200 90 L0 90 Z"
                                  fill="url(#area)"
                                />
                                <path
                                  d="M0 70 C 25 62, 45 55, 70 60 S 110 40, 140 44 S 175 26, 200 30"
                                  stroke="#7c5cfc"
                                  strokeWidth="2.2"
                                  strokeLinecap="round"
                                />
                                <circle cx="140" cy="44" r="3.2" fill="#7c5cfc" stroke="#fff" strokeWidth="1.6" />
                              </svg>
                              <span className="absolute right-3 top-0 rounded-md bg-[#7c5cfc] px-1.5 py-0.5 text-[8px] font-semibold text-white">
                                92%
                              </span>
                            </div>
                            <div className="mt-1 flex justify-between text-[7px] text-slate-400">
                              <span>Mon</span><span>Tue</span><span>Wed</span><span>Thu</span><span>Fri</span><span>Sat</span><span>Sun</span>
                            </div>
                          </div>

                          {/* sentiment donut */}
                          <div className="rounded-lg border border-slate-100 bg-white p-2.5 shadow-sm">
                            <p className="text-[9.5px] font-semibold text-slate-700">
                              Sentiment Analysis
                            </p>
                            <div className="mt-1 flex items-center gap-2">
                              <svg viewBox="0 0 42 42" className="h-[64px] w-[64px] -rotate-90">
                                <circle cx="21" cy="21" r="15.9" fill="none" stroke="#eef2f7" strokeWidth="6" />
                                <circle cx="21" cy="21" r="15.9" fill="none" stroke="#3b82f6" strokeWidth="6" strokeDasharray="72 28" />
                                <circle cx="21" cy="21" r="15.9" fill="none" stroke="#22d3ee" strokeWidth="6" strokeDasharray="18 82" strokeDashoffset="-72" />
                                <circle cx="21" cy="21" r="15.9" fill="none" stroke="#ec4899" strokeWidth="6" strokeDasharray="10 90" strokeDashoffset="-90" />
                              </svg>
                              <div className="space-y-1 text-[7.5px] text-slate-500">
                                <p className="flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-[#3b82f6]" />Positive 72%</p>
                                <p className="flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-[#22d3ee]" />Neutral 18%</p>
                                <p className="flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-[#ec4899]" />Negative 10%</p>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* floating waveform badge */}
                  <div className="hero-float absolute -right-4 top-1/3 hidden rounded-2xl border border-white/15 bg-gradient-to-br from-[#7c5cfc] to-[#4f46e5] p-3 shadow-[0_20px_50px_-12px_rgba(124,92,252,0.9)] sm:block">
                    <AudioLines className="h-7 w-7 text-white" />
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* ===================== 3 FEATURE CARDS ===================== */}
          <div className="relative mx-auto max-w-[1320px] px-5 pb-14 sm:px-8">
            <div className="grid gap-4 md:grid-cols-3">
              {[
                {
                  icon: AudioLines,
                  tint: "text-[#6ea8fe]",
                  bg: "from-[#3b82f6]/20 to-[#3b82f6]/0",
                  title: "Every call, transcribed and understood",
                  desc: "Sentiment, intent, and key moments captured automatically.",
                },
                {
                  icon: ShieldCheck,
                  tint: "text-[#a78bfa]",
                  bg: "from-[#7c5cfc]/20 to-[#7c5cfc]/0",
                  title: "Quality assurance without the busywork",
                  desc: "Consistent QA scoring across your entire support team.",
                },
                {
                  icon: TrendingUp,
                  tint: "text-[#6ea8fe]",
                  bg: "from-[#3b82f6]/20 to-[#3b82f6]/0",
                  title: "Coaching insights that actually land",
                  desc: "Surface the conversations that move performance forward.",
                },
              ].map((f) => (
                <div
                  key={f.title}
                  className="flex items-start gap-4 rounded-2xl border border-white/[0.07] bg-white/[0.03] p-5 backdrop-blur-sm transition-colors hover:border-white/[0.14] hover:bg-white/[0.05]"
                >
                  <span
                    className={`grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-gradient-to-br ${f.bg} ring-1 ring-white/10`}
                  >
                    <f.icon className={`h-6 w-6 ${f.tint}`} strokeWidth={1.8} />
                  </span>
                  <div>
                    <h3 className="text-[15px] font-semibold leading-snug text-white">
                      {f.title}
                    </h3>
                    <p className="mt-1.5 text-[13px] leading-relaxed text-slate-400">
                      {f.desc}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* ===================== TRUSTED BY ===================== */}
          <div className="relative mx-auto max-w-[1320px] px-5 pb-16 sm:px-8">
            <div className="flex items-center gap-5">
              <span className="h-px flex-1 bg-gradient-to-r from-transparent to-white/10" />
              <p className="text-[13px] text-slate-400">Trusted by forward-thinking companies</p>
              <span className="h-px flex-1 bg-gradient-to-l from-transparent to-white/10" />
            </div>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-x-12 gap-y-6 opacity-60">
              {["Acme", "Globex", "Initech", "Stark Industries", "Wayne Enterprises"].map((c) => (
                <span key={c} className="flex items-center gap-2 text-[16px] font-semibold text-slate-300">
                  <span className="grid h-6 w-6 place-items-center rounded-full border border-slate-500/60">
                    <span className="h-2 w-2 rounded-full bg-slate-400" />
                  </span>
                  {c}
                </span>
              ))}
            </div>
          </div>
        </section>

        {/* ===================== FEATURES ===================== */}
        <section id="features" className="relative border-t border-white/[0.06] py-24">
          <div className="mx-auto max-w-[1320px] px-5 sm:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.05] px-4 py-2 text-[12.5px] font-medium text-slate-200">
                <Sparkles className="h-4 w-4 text-[#8ea2ff]" />
                Platform Features
              </span>
              <h2 className="mt-5 text-[32px] font-bold leading-tight tracking-[-0.03em] text-white sm:text-[40px]">
                Everything you need to understand every conversation
              </h2>
              <p className="mt-4 text-[15.5px] leading-relaxed text-slate-400">
                A complete AI workspace for call analysis, quality assurance, and agent
                performance — in one place.
              </p>
            </div>

            <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { icon: AudioLines, title: "AI-Powered Call Analysis", desc: "Analyze conversations, identify intent, sentiment, and key moments automatically." },
                { icon: ShieldCheck, title: "Automated Quality Assurance", desc: "Evaluate every conversation consistently with intelligent quality scoring." },
                { icon: TrendingUp, title: "Agent Performance Analytics", desc: "Spot strengths, weaknesses, and performance trends across your whole team." },
                { icon: BarChart3, title: "Actionable Business Insights", desc: "Turn call data into structured reports and decisions you can act on." },
              ].map((f) => (
                <article
                  key={f.title}
                  className="group rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6 transition-all hover:-translate-y-1 hover:border-white/[0.14] hover:bg-white/[0.05]"
                >
                  <span className="grid h-12 w-12 place-items-center rounded-xl bg-gradient-to-br from-[#7c5cfc]/25 to-[#3b82f6]/10 ring-1 ring-white/10">
                    <f.icon className="h-6 w-6 text-[#a5b4fc] transition-transform group-hover:scale-110" strokeWidth={1.8} />
                  </span>
                  <h3 className="mt-5 text-[16px] font-semibold text-white">{f.title}</h3>
                  <p className="mt-2 text-[13.5px] leading-relaxed text-slate-400">{f.desc}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* ===================== HOW IT WORKS ===================== */}
        <section id="product" className="relative border-t border-white/[0.06] py-24">
          <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
            <div className="absolute left-1/2 top-0 h-[420px] w-[720px] -translate-x-1/2 rounded-full bg-[#635bff]/10 blur-[130px]" />
          </div>
          <div className="relative mx-auto max-w-[1320px] px-5 sm:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.05] px-4 py-2 text-[12.5px] font-medium text-slate-200">
                <Sparkles className="h-4 w-4 text-[#8ea2ff]" />
                How It Works
              </span>
              <h2 className="mt-5 text-[32px] font-bold leading-tight tracking-[-0.03em] text-white sm:text-[40px]">
                From raw calls to clear insights
              </h2>
            </div>

            <div className="mt-14 grid gap-8 md:grid-cols-3">
              {[
                { step: "01", icon: FileBarChart, title: "Upload or Import Calls", desc: "Drop in recorded conversations — bulk uploads and multiple audio formats supported." },
                { step: "02", icon: AudioLines, title: "AI Analyzes Conversations", desc: "Automatic transcription plus sentiment, topics, key moments, and quality scoring." },
                { step: "03", icon: BarChart3, title: "Get Insights & Reports", desc: "Explore dashboards, evaluate performance, and export reports your team can act on." },
              ].map((s) => (
                <div key={s.step} className="relative rounded-2xl border border-white/[0.07] bg-white/[0.03] p-7 text-center">
                  <span className="absolute right-5 top-4 text-[13px] font-bold text-white/10">{s.step}</span>
                  <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-gradient-to-br from-[#7c5cfc]/25 to-[#3b82f6]/10 ring-1 ring-white/10">
                    <s.icon className="h-7 w-7 text-[#a5b4fc]" strokeWidth={1.7} />
                  </span>
                  <h3 className="mt-5 text-[17px] font-semibold text-white">{s.title}</h3>
                  <p className="mt-2 text-[13.5px] leading-relaxed text-slate-400">{s.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ===================== BENEFITS ===================== */}
        <section id="benefits" className="relative border-t border-white/[0.06] py-24">
          <div className="mx-auto max-w-[1320px] px-5 sm:px-8">
            <div className="grid items-center gap-14 lg:grid-cols-2">
              <div>
                <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.05] px-4 py-2 text-[12.5px] font-medium text-slate-200">
                  <Sparkles className="h-4 w-4 text-[#8ea2ff]" />
                  Business Benefits
                </span>
                <h2 className="mt-5 text-[32px] font-bold leading-tight tracking-[-0.03em] text-white sm:text-[40px]">
                  Real results for your team
                </h2>
                <p className="mt-4 max-w-lg text-[15.5px] leading-relaxed text-slate-400">
                  Give your support organization the clarity it needs to move faster,
                  coach better, and keep customers happy.
                </p>

                <div className="mt-9 space-y-5">
                  {[
                    { title: "Save time on manual reviews", desc: "Cut manual call review time by up to 90% with automatic transcription and analysis." },
                    { title: "Improve customer experience", desc: "Understand sentiment at scale and fix the friction points that matter." },
                    { title: "Increase agent performance", desc: "Coach with data-backed feedback and track improvement over time." },
                    { title: "Make data-driven decisions", desc: "Turn conversations into reports leadership can trust." },
                  ].map((b, i) => (
                    <div key={b.title} className="flex items-start gap-4">
                      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-gradient-to-br from-[#7c5cfc] to-[#635bff] text-[13px] font-bold text-white">
                        {i + 1}
                      </span>
                      <div>
                        <p className="text-[15px] font-semibold text-white">{b.title}</p>
                        <p className="mt-1 text-[13.5px] leading-relaxed text-slate-400">{b.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* visual */}
              <div className="relative">
                <div aria-hidden="true" className="absolute -inset-6 rounded-[32px] bg-[#635bff]/15 blur-[70px]" />
                <div className="relative rounded-2xl border border-white/10 bg-white/[0.04] p-6 backdrop-blur-xl">
                  <div className="flex items-center justify-between">
                    <p className="text-[13px] font-medium text-slate-300">Team performance</p>
                    <span className="rounded-md bg-emerald-400/10 px-2 py-1 text-[11px] font-medium text-emerald-300">+18% this month</span>
                  </div>
                  <div className="mt-5 space-y-4">
                    {[
                      { label: "QA Score", value: 94, color: "from-[#7c5cfc] to-[#a855f7]" },
                      { label: "Customer Satisfaction", value: 89, color: "from-[#3b82f6] to-[#22d3ee]" },
                      { label: "Agent Efficiency", value: 78, color: "from-[#7c5cfc] to-[#3b82f6]" },
                    ].map((m) => (
                      <div key={m.label}>
                        <div className="mb-1.5 flex items-center justify-between text-[12.5px]">
                          <span className="text-slate-300">{m.label}</span>
                          <span className="font-semibold text-white">{m.value}%</span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-white/[0.06]">
                          <div
                            className={`h-full rounded-full bg-gradient-to-r ${m.color}`}
                            style={{ width: `${m.value}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ===================== CTA ===================== */}
        <section id="contact" className="relative overflow-hidden border-t border-white/[0.06] py-24">
          <div aria-hidden="true" className="pointer-events-none absolute inset-0">
            <div className="absolute left-1/2 top-1/2 h-[420px] w-[820px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-[#635bff]/20 blur-[130px]" />
          </div>
          <div className="relative mx-auto max-w-3xl px-5 text-center sm:px-8">
            <h2 className="text-[34px] font-bold leading-tight tracking-[-0.03em] text-white sm:text-[46px]">
              Turn every conversation into an opportunity
            </h2>
            <p className="mx-auto mt-5 max-w-2xl text-[16px] leading-relaxed text-slate-400">
              Start understanding your calls and improving your team&apos;s performance
              with AI-powered conversation intelligence.
            </p>
            <div className="mt-9">
              <Link
                href="/login"
                className="group inline-flex items-center gap-2.5 rounded-xl bg-gradient-to-r from-[#7c5cfc] to-[#635bff] px-8 py-4 text-[15px] font-semibold text-white shadow-[0_16px_40px_-12px_rgba(124,92,252,0.95)] transition-all hover:brightness-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070B1A]"
              >
                Get Started
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* ===================== FOOTER ===================== */}
      <footer id="about" className="border-t border-white/[0.06] bg-[#060914] py-16">
        <div className="mx-auto max-w-[1320px] px-5 sm:px-8">
          <div className="grid gap-12 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
            <div>
              <Wordmark />
              <p className="mt-4 max-w-xs text-[13.5px] leading-relaxed text-slate-400">
                AI-powered conversation intelligence for modern support teams.
              </p>
            </div>
            {[
              { title: "Product", links: ["Features", "Benefits", "How It Works", "Pricing"] },
              { title: "Company", links: ["About", "Careers", "Privacy", "Terms"] },
              { title: "Resources", links: ["Blog", "Case Studies", "Documentation", "Contact"] },
            ].map((col) => (
              <div key={col.title}>
                <h4 className="text-[13px] font-semibold uppercase tracking-[0.12em] text-slate-500">{col.title}</h4>
                <ul className="mt-4 space-y-3 text-[14px] text-slate-400">
                  {col.links.map((l) => (
                    <li key={l}>
                      <a href="#" className="transition-colors hover:text-white">{l}</a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          <div className="mt-12 flex flex-col items-center justify-between gap-4 border-t border-white/[0.06] pt-7 sm:flex-row">
            <p className="text-[13px] text-slate-500">© 2026 AgentSights. All rights reserved.</p>
            <div className="flex gap-6 text-[13px] text-slate-400">
              <a href="#!" className="transition-colors hover:text-white">Twitter</a>
              <a href="#!" className="transition-colors hover:text-white">LinkedIn</a>
              <a href="#!" className="transition-colors hover:text-white">Discord</a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}