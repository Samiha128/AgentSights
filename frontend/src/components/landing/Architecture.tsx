/**
 * Architecture section of the landing page. Pure inline SVG (no images, no extra dependency), so the
 * diagrams stay sharp, are versioned with the code and cannot drift into a stale PNG.
 * Server component: nothing here needs the browser.
 */

type Tone = "violet" | "sky" | "emerald" | "amber" | "slate" | "rose";

const TONES: Record<Tone, { fill: string; stroke: string; text: string }> = {
  violet: { fill: "#7c5cfc22", stroke: "#8b85ff88", text: "#e0e0ff" },
  sky: { fill: "#38bdf822", stroke: "#38bdf888", text: "#d6f1ff" },
  emerald: { fill: "#34d39922", stroke: "#34d39988", text: "#d3fbe9" },
  amber: { fill: "#fbbf2422", stroke: "#fbbf2488", text: "#fff0c7" },
  rose: { fill: "#fb718522", stroke: "#fb718588", text: "#ffe0e4" },
  slate: { fill: "#94a3b822", stroke: "#94a3b866", text: "#e2e8f0" },
};

function Box({
  x, y, w, h, title, lines = [], tone = "slate", dashed = false,
}: {
  x: number; y: number; w: number; h: number; title: string; lines?: string[]; tone?: Tone; dashed?: boolean;
}) {
  const t = TONES[tone];
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx={12} fill={t.fill} stroke={t.stroke} strokeWidth={1.3} strokeDasharray={dashed ? "5 4" : undefined} />
      <text x={x + w / 2} y={y + 22} textAnchor="middle" fontSize={13.5} fontWeight={600} fill={t.text}>{title}</text>
      {lines.map((l, i) => (
        <text key={i} x={x + w / 2} y={y + 41 + i * 15} textAnchor="middle" fontSize={11} fill="#94a3b8">{l}</text>
      ))}
    </g>
  );
}

function Arrow({ d, label, lx, ly, dashed = false }: { d: string; label?: string; lx?: number; ly?: number; dashed?: boolean }) {
  return (
    <g>
      <path d={d} fill="none" stroke="#8b85ff" strokeOpacity={0.75} strokeWidth={1.5} strokeDasharray={dashed ? "5 4" : undefined} markerEnd="url(#arrowhead)" />
      {label && lx != null && ly != null && (
        <text x={lx} y={ly} textAnchor="middle" fontSize={10.5} fill="#a5b4fc">{label}</text>
      )}
    </g>
  );
}

function Defs() {
  return (
    <defs>
      <marker id="arrowhead" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M0 0 L10 5 L0 10 z" fill="#8b85ff" />
      </marker>
    </defs>
  );
}

function Figure({ title, caption, children, viewBox }: { title: string; caption: string; viewBox: string; children: React.ReactNode }) {
  return (
    <figure className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 sm:p-6">
      <figcaption className="mb-4">
        <h3 className="text-[17px] font-semibold text-white">{title}</h3>
        <p className="mt-1 text-[13.5px] leading-relaxed text-slate-400">{caption}</p>
      </figcaption>
      <div className="overflow-x-auto">
        <svg viewBox={viewBox} role="img" aria-label={title} className="mx-auto h-auto w-full min-w-[640px] max-w-[1000px]" fontFamily="inherit">
          <Defs />
          {children}
        </svg>
      </div>
    </figure>
  );
}

/* ------------------------------------------------------------------ */
/* 1. Business architecture: who uses it and what value flows where    */
/* ------------------------------------------------------------------ */
function BusinessDiagram() {
  return (
    <Figure
      title="Business view: who uses it and what they get"
      caption="One company, three roles. Each role only sees what it needs: agents their own calls, heads their team, admins the whole company."
      viewBox="0 0 960 400"
    >
      {/* roles */}
      <text x={120} y={24} textAnchor="middle" fontSize={11} fill="#64748b" letterSpacing={1.5}>PEOPLE</text>
      <Box x={20} y={40} w={200} h={78} title="Support agent" lines={["Uploads own calls", "Sees own scores and coaching"]} tone="sky" />
      <Box x={20} y={160} w={200} h={78} title="Head of department" lines={["Sees the whole team", "Weekly team report"]} tone="violet" />
      <Box x={20} y={280} w={200} h={78} title="Admin" lines={["Manages companies and users", "Sees every call"]} tone="amber" />

      {/* platform */}
      <text x={480} y={24} textAnchor="middle" fontSize={11} fill="#64748b" letterSpacing={1.5}>AGENTSIGHTS</text>
      <rect x={300} y={40} width={360} height={318} rx={16} fill="#7c5cfc10" stroke="#8b85ff55" strokeDasharray="6 5" />
      <Box x={330} y={62} w={300} h={58} title="1. Call recording in" lines={["Audio file from the contact centre"]} tone="slate" />
      <Box x={330} y={146} w={300} h={78} title="2. AI listens and judges" lines={["Who said what, how it felt,", "was it solved, how well did the agent do"]} tone="violet" />
      <Box x={330} y={250} w={300} h={86} title="3. Numbers and advice out" lines={["Quality score, estimated CSAT,", "evidence quotes, coaching tips,", "weekly report with a written summary"]} tone="emerald" />
      <Arrow d="M480 120 L480 144" />
      <Arrow d="M480 224 L480 248" />

      {/* outcomes */}
      <text x={820} y={24} textAnchor="middle" fontSize={11} fill="#64748b" letterSpacing={1.5}>VALUE</text>
      <Box x={720} y={40} w={220} h={78} title="Faster coaching" lines={["Every call reviewed, not 2%", "Tips tied to real quotes"]} tone="emerald" />
      <Box x={720} y={160} w={220} h={78} title="Fair, visible quality" lines={["Same rubric for every call", "Trends per agent and team"]} tone="emerald" />
      <Box x={720} y={280} w={220} h={78} title="Less manual reporting" lines={["Reports generated weekly", "Managers read, not compile"]} tone="emerald" />

      {/* flows */}
      <Arrow d="M220 79 C 260 79, 280 91, 328 91" label="upload" lx={272} ly={72} />
      <Arrow d="M220 199 C 260 199, 280 190, 328 190" label="upload" lx={272} ly={187} />
      <Arrow d="M220 319 C 260 319, 280 300, 328 300" label="review" lx={272} ly={331} />
      <Arrow d="M630 293 C 670 293, 690 79, 718 79" />
      <Arrow d="M630 293 C 670 293, 690 199, 718 199" />
      <Arrow d="M630 300 L 718 319" />
    </Figure>
  );
}

/* ------------------------------------------------------------------ */
/* 2. AI pipeline                                                     */
/* ------------------------------------------------------------------ */
function PipelineDiagram() {
  const steps: { t: string; a: string; b: string; tone: Tone }[] = [
    { t: "Transcription", a: "faster-whisper", b: "small.en, CPU int8", tone: "sky" },
    { t: "Diarization", a: "pyannote", b: "who spoke when", tone: "sky" },
    { t: "Behavioural", a: "pure Python", b: "silences, talk ratio", tone: "slate" },
    { t: "Sentiment", a: "LLM, else local", b: "zero-shot fallback", tone: "violet" },
    { t: "LLM analysis", a: "summary, intent,", b: "rubric + evidence", tone: "violet" },
    { t: "Scoring", a: "pure functions", b: "quality, est. CSAT", tone: "emerald" },
  ];
  return (
    <Figure
      title="The analysis pipeline, step by step"
      caption="Runs in a background worker. Each step reports progress to the database, so the UI can show live status and timers. A failed optional step is skipped and recorded, not fatal."
      viewBox="0 0 960 170"
    >
      {steps.map((s, i) => {
        const x = 8 + i * 158;
        return (
          <g key={s.t}>
            <Box x={x} y={34} w={136} h={84} title={s.t} lines={[s.a, s.b]} tone={s.tone} />
            <text x={x + 68} y={24} textAnchor="middle" fontSize={11} fill="#64748b">{i + 1}</text>
            {i < steps.length - 1 && <Arrow d={`M${x + 136} 76 L${x + 156} 76`} />}
          </g>
        );
      })}
      <text x={480} y={150} textAnchor="middle" fontSize={11} fill="#64748b">
        Scoring is deterministic and unit-tested: quality = 50% behavioural + 50% rubric. The LLM never computes the final numbers.
      </text>
    </Figure>
  );
}

/* ------------------------------------------------------------------ */
/* 3. Technical architecture                                          */
/* ------------------------------------------------------------------ */
function TechnicalDiagram() {
  return (
    <Figure
      title="Technical view: containers and request flow"
      caption="Docker Compose locally. The API never runs the AI inline: upload returns immediately and a Celery worker does the heavy work, so web requests stay fast."
      viewBox="0 0 1000 470"
    >
      <Box x={20} y={30} w={150} h={64} title="Browser" lines={["httpOnly JWT cookies"]} tone="slate" />
      <Box x={230} y={30} w={190} h={64} title="Next.js 16 frontend" lines={["React 19, zustand, axios"]} tone="sky" />
      <Box x={480} y={30} w={230} h={64} title="Django 5 + DRF  (web)" lines={["auth, throttling, visibility"]} tone="violet" />
      <Box x={780} y={30} w={190} h={64} title="PostgreSQL" lines={["users, calls, reports"]} tone="emerald" />

      <Arrow d="M170 62 L228 62" />
      <Arrow d="M420 62 L478 62" label="/api proxy" lx={449} ly={52} />
      <Arrow d="M710 62 L778 62" />

      <Box x={480} y={170} w={230} h={64} title="Redis" lines={["Celery broker / queue"]} tone="amber" />
      <Arrow d="M595 94 L595 168" label="enqueue analyse_call" lx={680} ly={136} />

      <Box x={480} y={310} w={230} h={96} title="Celery worker" lines={["concurrency 1, models preloaded", "Whisper, pyannote, scoring"]} tone="violet" />
      <Arrow d="M595 234 L595 308" label="consume" lx={638} ly={276} />
      <Arrow d="M710 380 C 990 380, 995 200, 940 96" label="progress + results" lx={900} ly={400} />

      <Box x={780} y={170} w={190} h={64} title="Groq (LLM API)" lines={["sentiment, analysis, summaries"]} tone="rose" dashed />
      <Arrow d="M710 340 C 740 330, 760 250, 780 215" dashed />

      <Box x={230} y={170} w={190} h={64} title="Celery beat" lines={["weekly report schedule"]} tone="amber" />
      <Arrow d="M420 202 L478 202" />

      <Box x={230} y={310} w={190} h={64} title="migrate (one-shot)" lines={["applies DB migrations first"]} tone="slate" dashed />
      <Arrow d="M325 310 C 325 180, 325 130, 478 80" dashed />

      <Box x={20} y={170} w={150} h={64} title="Volumes" lines={["pgdata, media, models"]} tone="slate" dashed />

      <text x={500} y={450} textAnchor="middle" fontSize={11} fill="#64748b">
        Auth: JWT in httpOnly cookies, SameSite=Lax. Objects a user may not see return 404, not 403, so ids cannot be probed.
      </text>
    </Figure>
  );
}

/* ------------------------------------------------------------------ */
/* 4. Hosted demo architecture                                        */
/* ------------------------------------------------------------------ */
function DemoDiagram() {
  return (
    <Figure
      title="How this hosted demo differs"
      caption="Free hosting cannot run Whisper and pyannote, so the public demo replays analyses that the real pipeline produced locally. Nothing in the results is invented."
      viewBox="0 0 960 250"
    >
      <Box x={10} y={20} w={150} h={70} title="Visitor" lines={["clicks a sample call"]} tone="slate" />
      <Box x={210} y={20} w={190} h={70} title="Vercel" lines={["Next.js, rewrites /api/*"]} tone="sky" />
      <Box x={450} y={20} w={220} h={70} title="Render (Docker)" lines={["Django + gunicorn, SQLite"]} tone="violet" />
      <Box x={720} y={20} w={230} h={70} title="demo_calls.json" lines={["precomputed real analyses"]} tone="emerald" />
      <Arrow d="M160 55 L208 55" />
      <Arrow d="M400 55 L448 55" label="same site: cookies work" lx={424} ly={110} />
      <Arrow d="M670 55 L718 55" label="match by SHA-256" lx={694} ly={110} />

      <Box x={10} y={150} w={440} h={70} title="Offline, on a developer machine" lines={["Real pipeline (Whisper, pyannote, LLM) analyses the 8 sample calls,", "then `manage.py export_demo` writes the JSON."]} tone="amber" dashed />
      <Arrow d="M450 185 C 600 185, 800 185, 835 92" dashed />
      <text x={630} y={215} textAnchor="middle" fontSize={11} fill="#64748b">Any file that is not one of the samples is refused in demo mode.</text>
    </Figure>
  );
}

/* ------------------------------------------------------------------ */
/* Section                                                            */
/* ------------------------------------------------------------------ */
export default function ArchitectureSection() {
  return (
    <section id="architecture" className="relative border-t border-white/[0.06] py-24">
      <div className="relative mx-auto max-w-[1320px] px-5 sm:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.05] px-4 py-2 text-[12.5px] font-medium text-slate-200">
            Architecture
          </span>
          <h2 className="mt-5 text-[32px] font-bold leading-tight tracking-[-0.03em] text-white sm:text-[40px]">
            What it is and how it is built
          </h2>
          <p className="mt-4 text-[15.5px] leading-relaxed text-slate-400">
            AgentSights is a portfolio project: a call-analysis platform for support teams. A recording goes in, and a
            transcript, who-said-what, sentiment, a quality score with quoted evidence, coaching tips and weekly
            reports come out. Below is the same system seen by a manager and by an engineer.
          </p>
        </div>

        <div className="mt-12 space-y-8">
          <BusinessDiagram />
          <PipelineDiagram />
          <TechnicalDiagram />
          <DemoDiagram />
        </div>

        <div className="mt-12 grid gap-6 md:grid-cols-2">
          <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-6">
            <h3 className="text-[16px] font-semibold text-white">Decisions worth a look</h3>
            <ul className="mt-3 space-y-2 text-[13.5px] leading-relaxed text-slate-400">
              <li>• The LLM judges and quotes evidence; scoring is plain tested code, so numbers are reproducible.</li>
              <li>• Heavy AI work is asynchronous (Celery + Redis); the API stays responsive and shows live progress.</li>
              <li>• Visibility is enforced in one selector layer; hidden objects return 404.</li>
              <li>• Pipeline falls back (local sentiment, skipped steps) instead of failing the whole call.</li>
              <li>• Reports: pure maths in one module, database access in another, both unit-tested.</li>
            </ul>
          </div>
          <div className="rounded-2xl border border-amber-400/20 bg-amber-400/[0.04] p-6">
            <h3 className="text-[16px] font-semibold text-amber-200">Honest limits</h3>
            <ul className="mt-3 space-y-2 text-[13.5px] leading-relaxed text-slate-400">
              <li>• The sample calls use synthetic voices written to test specific behaviours.</li>
              <li>• This hosted demo replays precomputed analyses; it does not run the models live.</li>
              <li>• Estimated CSAT is a rule-based estimate, not a customer survey.</li>
              <li>• Sentiment labels are not yet fully human-reviewed, so quoted accuracy is provisional.</li>
              <li>• The pipeline judges behaviour, not whether an agent&apos;s factual claims are true.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
