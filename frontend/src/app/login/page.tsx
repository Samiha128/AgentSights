"use client";

import Link from "next/link";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowRight,
  AudioLines,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  User,
} from "lucide-react";
import { useAuthStore } from "@/store/authStore";
import { authApi } from "@/lib/api";
import { errorMessage } from "@/lib/mappers";

const FEATURES = [
  {
    icon: AudioLines,
    title: "Every call, transcribed and understood",
    description: "Sentiment, intent, and key moments captured automatically.",
  },
  {
    icon: ShieldCheck,
    title: "Quality assurance without the busywork",
    description: "Consistent QA scoring across your entire support team.",
  },
  {
    icon: TrendingUp,
    title: "Coaching insights that actually land",
    description: "Surface the conversations that move performance forward.",
  },
];

const WAVEFORM = Array.from({ length: 64 }, (_, i) => {
  const wave =
    Math.sin(i * 0.52) * 0.5 +
    Math.sin(i * 0.19 + 1.3) * 0.32 +
    Math.sin(i * 1.35) * 0.18;
  return Math.max(16, Math.min(96, Math.round(42 + wave * 38)));
});

function BrandMark({ className = "" }: { className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={`relative inline-flex shrink-0 items-center justify-center overflow-hidden rounded-[13px] bg-gradient-to-br from-[#8b7cff] via-[#635bff] to-[#3b82f6] shadow-[0_10px_28px_-8px_rgba(99,91,255,0.75)] ${className}`}
    >
      <span className="absolute inset-0 bg-[linear-gradient(135deg,rgba(255,255,255,0.35),transparent_55%)]" />
      <svg viewBox="0 0 32 32" fill="none" className="relative h-[58%] w-[58%]">
        <path
          d="M6 16.5v3"
          stroke="#fff"
          strokeWidth="2.6"
          strokeLinecap="round"
          opacity="0.85"
        />
        <path
          d="M11 12.5v11"
          stroke="#fff"
          strokeWidth="2.6"
          strokeLinecap="round"
          opacity="0.92"
        />
        <path d="M16 8.5v19" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
        <path d="M21 12v12" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" opacity="0.92" />
        <path d="M26 16v4" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" opacity="0.85" />
      </svg>
    </span>
  );
}

function Wordmark({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-3 ${className}`}>
      <BrandMark className="h-10 w-10" />
      <span className="text-[19px] font-semibold tracking-[-0.025em] text-white">
        Agent
        <span className="bg-gradient-to-r from-[#c7d2fe] to-[#93c5fd] bg-clip-text text-transparent">
          Sights
        </span>
      </span>
    </span>
  );
}

export default function LoginPage() {
  const router = useRouter();
  const { setAuth, isAuthenticated } = useAuthStore();
  const [formData, setFormData] = useState({
    username: "",
    password: "",
  });
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  // Redirect if already authenticated
  useEffect(() => {
    if (isAuthenticated()) {
      router.push("/dashboard");
    }
  }, [isAuthenticated, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);

    try {
      const response = await authApi.login(
        formData.username,
        formData.password,
      );
      const data = response.data;

      // Store user in Zustand — tokens are in httpOnly cookies set by the server
      setAuth(data.user);

      router.push("/dashboard");
    } catch (err: any) {
      setError(errorMessage(err, "Invalid credentials. Please try again."));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div
      className="relative min-h-dvh overflow-hidden bg-[#06070d] text-white selection:bg-[#635bff]/40 selection:text-white"
      style={{
        fontFamily: "var(--font-geist-sans), ui-sans-serif, system-ui, sans-serif",
      }}
    >
      <style>{`
        @keyframes login-drift {
          0% { transform: translate3d(0, 0, 0) scale(1); }
          50% { transform: translate3d(3%, -4%, 0) scale(1.06); }
          100% { transform: translate3d(-3%, 3%, 0) scale(0.97); }
        }
        @keyframes login-rise {
          from { opacity: 0; transform: translateY(16px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .login-drift-a { animation: login-drift 26s ease-in-out infinite alternate; }
        .login-drift-b { animation: login-drift 32s ease-in-out infinite alternate-reverse; }
        .login-rise { animation: login-rise 0.9s cubic-bezier(0.22, 1, 0.36, 1) both; }
        .login-delay-2 { animation-delay: 0.2s; }
        @media (max-height: 880px) {
          .login-insight {
            display: none;
          }
        }
        @media (prefers-reduced-motion: reduce) {
          .login-drift-a,
          .login-drift-b,
          .login-rise {
            animation: none !important;
          }
        }
      `}</style>

      {/* Ambient background */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="login-drift-a absolute -left-52 -top-56 h-[46rem] w-[46rem] rounded-full bg-[#635bff]/25 blur-[150px]" />
        <div className="login-drift-b absolute -right-40 top-1/4 h-[38rem] w-[38rem] rounded-full bg-[#0ea5e9]/15 blur-[150px]" />
        <div className="login-drift-a absolute -bottom-64 left-1/3 h-[40rem] w-[40rem] rounded-full bg-[#a855f7]/15 blur-[160px]" />
        <div className="login-grid absolute inset-0" />
        <div className="login-vignette absolute inset-0" />
      </div>

      <main className="relative z-10 mx-auto flex min-h-dvh w-full max-w-[1500px] flex-col lg:grid lg:grid-cols-[1.05fr_0.95fr]">
        {/* Brand panel */}
        <aside className="relative hidden flex-col justify-center gap-8 px-12 py-10 lg:flex xl:gap-9 xl:px-16 xl:py-10">
          <Link
            href="/"
            prefetch={false}
            aria-label="AgentSights home"
            className="inline-flex w-fit items-center rounded-lg transition-opacity hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-4 focus-visible:ring-offset-[#06070d]"
          >
            <Wordmark />
          </Link>

          <div className="login-rise max-w-[35rem]">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] px-3.5 py-1.5 text-[12px] font-medium text-slate-300 backdrop-blur-md">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-70" />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-emerald-400" />
              </span>
              Conversation intelligence, live
            </span>

            <h1 className="mt-6 text-[40px] font-semibold leading-[1.05] tracking-[-0.035em] text-white xl:text-[46px]">
              Hear what your customers are{" "}
              <span className="bg-gradient-to-r from-[#a5b4fc] via-[#c4b5fd] to-[#7dd3fc] bg-clip-text text-transparent">
                really saying.
              </span>
            </h1>

            <p className="mt-5 max-w-[30rem] text-[14.5px] leading-[1.7] text-slate-400">
              AgentSights turns every support conversation into clear, actionable
              intelligence — sentiment, quality, and coaching in one calm
              workspace.
            </p>

            <ul className="mt-8 space-y-4">
              {FEATURES.map(({ icon: Icon, title, description }) => (
                <li key={title} className="flex items-start gap-4">
                  <span className="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-xl border border-white/[0.08] bg-white/[0.04] text-[#a5b4fc]">
                    <Icon className="h-[18px] w-[18px]" strokeWidth={1.8} />
                  </span>
                  <div>
                    <p className="text-[14px] font-medium text-slate-200">{title}</p>
                    <p className="mt-1 text-[13px] leading-relaxed text-slate-400">
                      {description}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          </div>

          {/* Product insight illustration */}
          <div className="login-insight login-rise login-delay-2 relative max-w-[35rem] overflow-hidden rounded-2xl border border-white/[0.08] bg-white/[0.035] p-4 shadow-[0_30px_60px_-30px_rgba(0,0,0,0.8)] backdrop-blur-xl">
            <div className="flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <span className="grid h-9 w-9 place-items-center rounded-lg bg-[#635bff]/15 text-[#a5b4fc]">
                  <AudioLines className="h-[18px] w-[18px]" />
                </span>
                <div>
                  <p className="text-[12.5px] font-medium text-slate-200">
                    Call analysis
                  </p>
                  <p className="text-[11px] text-slate-400">Support · 04:32</p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/20 bg-emerald-400/[0.08] px-2.5 py-1 text-[10.5px] font-medium text-emerald-300">
                <span className="h-1 w-1 rounded-full bg-emerald-400" />
                Positive
              </span>
            </div>

            <div aria-hidden="true" className="mt-4 flex h-8 items-end gap-[2px]">
              {WAVEFORM.map((height, index) => (
                <span
                  key={index}
                  className="flex-1 rounded-full bg-gradient-to-t from-[#635bff]/25 to-[#a5b4fc]/80"
                  style={{ height: `${height}%` }}
                />
              ))}
            </div>

            <div className="mt-4 grid grid-cols-3 gap-2.5">
              <div className="rounded-xl border border-white/[0.06] bg-white/[0.03] px-3 py-2">
                <p className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-400">
                  QA score
                </p>
                <p className="mt-1 text-[14px] font-semibold text-white">
                  94<span className="text-[11px] font-normal text-slate-400">/100</span>
                </p>
              </div>
              <div className="rounded-xl border border-white/[0.06] bg-white/[0.03] px-3 py-2">
                <p className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-400">
                  Sentiment
                </p>
                <p className="mt-1 text-[14px] font-semibold text-white">0.92</p>
              </div>
              <div className="rounded-xl border border-white/[0.06] bg-white/[0.03] px-3 py-2">
                <p className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-400">
                  Talk ratio
                </p>
                <p className="mt-1 text-[14px] font-semibold text-white">62%</p>
              </div>
            </div>
          </div>
        </aside>

        {/* Sign-in panel */}
        <section className="relative flex flex-1 flex-col items-center justify-center px-5 py-10 sm:px-8 lg:px-10 lg:py-12">
          <div className="mb-9 flex flex-col items-center text-center lg:hidden">
            <Link
              href="/"
              prefetch={false}
              aria-label="AgentSights home"
              className="inline-flex items-center rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-4 focus-visible:ring-offset-[#06070d]"
            >
              <Wordmark />
            </Link>
            <p className="mt-4 max-w-[19rem] text-[13.5px] leading-relaxed text-slate-400">
              AI-powered conversation intelligence for modern support teams.
            </p>
          </div>

          <div className="login-rise w-full max-w-[27rem]">
            <div className="relative overflow-hidden rounded-[26px] border border-white/[0.09] bg-[#0a0d16]/85 p-6 shadow-[0_50px_120px_-40px_rgba(0,0,0,0.95)] backdrop-blur-2xl sm:p-9">
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-x-10 top-0 h-px bg-gradient-to-r from-transparent via-[#a5b4fc]/70 to-transparent"
              />
              <div
                aria-hidden="true"
                className="pointer-events-none absolute -right-20 -top-24 h-52 w-52 rounded-full bg-[#635bff]/20 blur-3xl"
              />

              <div className="relative">
                <div className="mb-7">
                  <p className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-[#a5b4fc]">
                    <Sparkles className="h-3.5 w-3.5" />
                    Welcome back
                  </p>
                  <h2 className="mt-3 text-[25px] font-semibold tracking-[-0.025em] text-white sm:text-[27px]">
                    Sign in to your workspace
                  </h2>
                  <p className="mt-2 text-[13.5px] leading-relaxed text-slate-400">
                    Enter your credentials to continue to AgentSights.
                  </p>
                </div>

                {error && (
                  <div
                    role="alert"
                    className="mb-6 flex items-start gap-3 rounded-xl border border-rose-400/20 bg-rose-500/[0.08] px-4 py-3.5"
                  >
                    <AlertCircle className="mt-0.5 h-[18px] w-[18px] shrink-0 text-rose-400" />
                    <p className="text-[13.5px] leading-relaxed text-rose-200">
                      {error}
                    </p>
                  </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-5">
                  {/* Username Field */}
                  <div>
                    <label
                      htmlFor="username"
                      className="mb-2 block text-[13px] font-medium text-slate-300"
                    >
                      Username
                    </label>
                    <div className="group relative">
                      <User className="pointer-events-none absolute left-3.5 top-1/2 h-[18px] w-[18px] -translate-y-1/2 text-slate-500 transition-colors group-focus-within:text-[#a5b4fc]" />
                      <input
                        id="username"
                        type="text"
                        required
                        value={formData.username}
                        onChange={(e) =>
                          setFormData({ ...formData, username: e.target.value })
                        }
                        className="h-12 w-full rounded-xl border border-white/10 bg-white/[0.035] pl-11 pr-4 text-[16px] text-white transition-all duration-200 placeholder:text-slate-400/70 hover:border-white/20 focus:border-[#8b85ff]/70 focus:bg-white/[0.05] focus:outline-none focus:ring-4 focus-ring-[#635bff]/15 disabled:cursor-not-allowed disabled:opacity-60 sm:text-[14px]"
                        placeholder="Enter your username"
                        autoComplete="username"
                        autoCapitalize="none"
                        spellCheck={false}
                        disabled={isLoading}
                      />
                    </div>
                  </div>

                  {/* Password Field */}
                  <div>
                    <label
                      htmlFor="password"
                      className="mb-2 block text-[13px] font-medium text-slate-300"
                    >
                      Password
                    </label>
                    <div className="group relative">
                      <LockKeyhole className="pointer-events-none absolute left-3.5 top-1/2 h-[18px] w-[18px] -translate-y-1/2 text-slate-500 transition-colors group-focus-within:text-[#a5b4fc]" />
                      <input
                        id="password"
                        type={showPassword ? "text" : "password"}
                        required
                        value={formData.password}
                        onChange={(e) =>
                          setFormData({ ...formData, password: e.target.value })
                        }
                        className="h-12 w-full rounded-xl border border-white/10 bg-white/[0.035] pl-11 pr-12 text-[16px] text-white transition-all duration-200 placeholder:text-slate-400/70 hover:border-white/20 focus:border-[#8b85ff]/70 focus:bg-white/[0.05] focus:outline-none focus:ring-4 focus-ring-[#635bff]/15 disabled:cursor-not-allowed disabled:opacity-60 sm:text-[14px]"
                        placeholder="Enter your password"
                        autoComplete="current-password"
                        disabled={isLoading}
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-2 top-1/2 grid h-8 w-8 -translate-y-1/2 place-items-center rounded-lg text-slate-500 transition-colors hover:bg-white/[0.06] hover:text-slate-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#635bff]/60 disabled:cursor-not-allowed"
                        disabled={isLoading}
                        aria-label={showPassword ? "Hide password" : "Show password"}
                        aria-pressed={showPassword}
                      >
                        {showPassword ? (
                          <EyeOff className="h-[18px] w-[18px]" />
                        ) : (
                          <Eye className="h-[18px] w-[18px]" />
                        )}
                      </button>
                    </div>
                  </div>

                  {/* Submit Button */}
                  <button
                    type="submit"
                    disabled={isLoading}
                    aria-busy={isLoading}
                    className="group relative flex h-12 w-full items-center justify-center gap-2 overflow-hidden rounded-xl bg-[#635ff] text-[14.5px] font-semibold text-white shadow-[0_10px_30px_-10px_rgba(99,91,255,0.9)] transition-all duration-200 hover:shadow-[0_14px_38px_-10px_rgba(99,91,255,0.95)] hover:brightness-110 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#06070d] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:brightness-100"
                  >
                    <span
                      aria-hidden="true"
                      className="absolute inset-0 -translate-x-full bg-[linear-gradient(110deg,transparent,rgba(255,255,255,0.22),transparent)] transition-transform duration-700 group-hover:translate-x-full"
                    />
                    {isLoading ? (
                      <>
                        <Loader2 className="h-[18px] w-[18px] animate-spin" />
                        <span>Signing in…</span>
                      </>
                    ) : (
                      <>
                        <span>Sign in</span>
                        <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" />
                      </>
                    )}
                  </button>
                </form>

                {process.env.NEXT_PUBLIC_DEMO_MODE === "1" && (
                  <div className="mt-5 rounded-xl border border-white/10 bg-white/[0.04] p-4">
                    <p className="text-[12px] font-medium text-slate-200">Demo accounts, one click to fill in</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {[
                        ["demo_agent", "Agent"],
                        ["demo_head", "Head of department"],
                        ["demo_admin", "Admin"],
                      ].map(([username, label]) => (
                        <button
                          key={username}
                          type="button"
                          onClick={() => setFormData({ username, password: process.env.NEXT_PUBLIC_DEMO_PASSWORD || "demo-AgentSights-2026" })}
                          className="rounded-lg border border-white/10 px-3 py-1.5 text-[12px] text-slate-300 transition-colors hover:border-white/25 hover:text-white"
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                    <p className="mt-3 text-[11px] leading-relaxed text-slate-500">
                      Showcase mode: the sample calls show analysis computed ahead of time by the real pipeline. Uploading your own audio is disabled here.
                    </p>
                  </div>
                )}

                <div className="mt-6 flex items-center justify-center gap-2 text-[11.5px] text-slate-400">
                  <Lock className="h-3.5 w-3.5" />
                  <span>Protected by secure, HTTP-only sessions</span>
                </div>
              </div>
            </div>
          </div>

          <p className="mt-7 text-center text-[13px] text-slate-400">
            Don&apos;t have an account?{" "}
            <Link
              href="/"
              prefetch={false}
              className="rounded font-medium text-[#a5b4fc] transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#a5b4fc]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#06070d]"
            >
              Explore AgentSights
            </Link>
          </p>
        </section>
      </main>
    </div>
  );
}