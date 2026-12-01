import { Icon, getIdentity, type IconName } from "@sangama/ds";
import { Link } from "react-router-dom";
import { Logo } from "./Shell";

const HOME: Record<string, string> = { buyer: "/buyer", coordinator: "/coordinator", admin: "/admin" };

/* The hero band: one orchestrated motion. Each maker's signed share turns in as a lacquer band,
   the unsigned remainder stays hatched until the fifth maker signs. Respects reduced motion. */
function HeroBand() {
  const shares = [
    { who: "Maker 1", qty: 60, c: "#A13E26" },
    { who: "Maker 2", qty: 60, c: "#F4702A" },
    { who: "Maker 3", qty: 60, c: "#4A4994" },
    { who: "Maker 4", qty: 60, c: "#47FFAA" },
    { who: "Maker 5", qty: 60, c: "#FFF4EF" },
  ];
  return (
    <figure className="m-0 rounded-[var(--radius-panel)] bg-navy p-6 text-cream sm:p-8">
      <div className="mb-4 flex items-baseline justify-between">
        <span className="font-display text-lg font-bold">Order: 300 lacquered rattles</span>
        <span className="text-sm text-cream/70">due in 30 days</span>
      </div>
      <div
        className="flex h-14 gap-[3px] overflow-hidden rounded-full ring-2 ring-cream/30"
        role="img"
        aria-label="300 pieces: five makers have each signed for 60"
      >
        {shares.map((s, i) => (
          <span
            key={s.who}
            className="hero-band block h-full"
            style={{ flexGrow: s.qty, background: s.c, animationDelay: `${300 + i * 260}ms` }}
          />
        ))}
      </div>
      <figcaption className="mt-4 grid grid-cols-5 gap-1 text-xs text-cream/75">
        {shares.map((s) => (
          <span key={s.who}>
            {s.who}
            <br />
            <span className="font-semibold text-cream">{s.qty} signed</span>
          </span>
        ))}
      </figcaption>
      <div className="mt-6 flex items-center gap-3 rounded-[var(--radius-control)] bg-white/10 px-4 py-3">
        <Icon name="shield" />
        <p className="m-0 text-sm">Quote approved by the guard: every piece is signed, by the date, above every maker's private floor.</p>
      </div>
    </figure>
  );
}

const STEPS: [IconName, string, string][] = [
  [
    "phone",
    "Makers sign what they can really make",
    "Each maker gives a missed call. We call back in Kannada; she states how many, by when, and the least she accepts, hears it read back, and presses 1.",
  ],
  [
    "orders",
    "You ask for what you need",
    "Tell us the design, quantity and date. No catalogue of promises: we look at what has actually been signed.",
  ],
  [
    "shield",
    "The guard quotes only what is signed",
    "A deterministic check covers every piece, every date and every maker's floor. If 60 pieces are missing, you see exactly that.",
  ],
  [
    "layers",
    "Tracked stage by stage, paid on delivery",
    "Makers report each stage by phone. Payment goes through a licensed aggregator; we never hold money.",
  ],
];

const NEVER: [string, string][] = [
  ["Promise unsigned pieces", "A quote exists only when every piece is covered by a maker's signed commitment."],
  ["Show a label without proof", "“GI” or “Handloom” appears only with a registry reference. Every claim shows how it is known."],
  ["Expose a maker's price", "Private floors stay encrypted and never reach buyers or coordinators."],
  ["Penalise a maker automatically", "Withdrawals are allowed. Finished stages are always paid. Deductions need her approval."],
];

export function Landing() {
  const id = getIdentity();
  const appHref = id ? (HOME[id.role] ?? "/signin") : "/signin";
  return (
    <div className="min-h-screen bg-cream">
      <a href="#how" className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:bg-cream focus:p-2">
        Skip to content
      </a>
      <header className="mx-auto flex max-w-7xl items-center justify-between px-4 py-5 sm:px-8">
        <Logo tone="dark" />
        <nav aria-label="Site" className="flex items-center gap-2 sm:gap-6">
          <a href="#how" className="hidden font-semibold text-navy no-underline sm:inline">
            How it works
          </a>
          <a href="#trust" className="hidden font-semibold text-navy no-underline sm:inline">
            Our rules
          </a>
          <Link
            to={appHref}
            className="inline-flex min-h-11 items-center rounded-[var(--radius-control)] bg-navy px-5 font-semibold text-cream no-underline hover:bg-navy-soft"
          >
            {id ? "Open dashboard" : "Sign in"}
          </Link>
        </nav>
      </header>

      <main>
        <section className="mx-auto grid max-w-7xl items-center gap-12 px-4 pt-8 pb-20 sm:px-8 lg:grid-cols-[1.1fr_1fr] lg:pt-16">
          <div>
            <p className="m-0 mb-4 inline-flex items-center gap-2 rounded-full bg-cream-deep px-3 py-1 text-sm font-semibold">
              <Icon name="spark" size={16} /> Pilot: Channapatna wood and lacquer toys
            </p>
            <h1 className="m-0 font-display text-4xl leading-[1.05] font-bold sm:text-6xl">
              Bulk orders from artisan clusters, with every piece signed for.
            </h1>
            <p className="m-0 mt-6 max-w-xl text-lg text-navy-soft">
              SANGAMA turns many small workshops into one reliable supplier. Each maker commits only what she can make, by voice and keypad,
              and nothing is quoted to you that has not been signed.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to={id?.role === "buyer" ? "/buyer/new" : "/signin"}
                className="inline-flex min-h-12 items-center gap-2 rounded-[var(--radius-control)] bg-rust px-6 font-semibold text-cream no-underline hover:bg-rust-deep"
              >
                Request a quote <Icon name="arrow" />
              </Link>
              <a
                href="#how"
                className="inline-flex min-h-12 items-center rounded-[var(--radius-control)] px-6 font-semibold text-navy ring-2 ring-inset ring-navy no-underline hover:bg-cream-deep"
              >
                See how it works
              </a>
            </div>
            <dl className="mt-10 grid max-w-lg grid-cols-3 gap-6">
              {[
                ["100%", "of quoted pieces signed by a named maker"],
                ["0", "money held by SANGAMA"],
                ["kn + en", "voice-first, keypad-confirmed"],
              ].map(([v, l]) => (
                <div key={l}>
                  <dt className="sr-only">{l}</dt>
                  <dd className="m-0 font-display text-2xl font-bold">{v}</dd>
                  <dd className="m-0 text-sm text-navy-soft">{l}</dd>
                </div>
              ))}
            </dl>
          </div>
          <HeroBand />
        </section>

        <section id="how" className="border-y border-line bg-white">
          <div className="mx-auto max-w-7xl px-4 py-20 sm:px-8">
            <h2 className="m-0 max-w-2xl font-display text-3xl font-bold">From a missed call to a delivered order</h2>
            <ol className="m-0 mt-10 grid list-none gap-6 p-0 md:grid-cols-2 lg:grid-cols-4">
              {STEPS.map(([icon, title, body], i) => (
                <li key={title} className="flex flex-col gap-3">
                  <div className="flex items-center gap-3">
                    <span className="flex h-11 w-11 items-center justify-center rounded-full bg-navy text-cream">
                      <Icon name={icon} />
                    </span>
                    <span className="font-display text-sm font-bold text-navy-soft">Step {i + 1}</span>
                  </div>
                  <h3 className="m-0 font-display text-xl font-bold">{title}</h3>
                  <p className="m-0 text-navy-soft">{body}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section id="trust" className="mx-auto max-w-7xl px-4 py-20 sm:px-8">
          <div className="grid gap-12 lg:grid-cols-[1fr_1.4fr]">
            <div>
              <h2 className="m-0 font-display text-3xl font-bold">What SANGAMA will never do</h2>
              <p className="m-0 mt-4 text-navy-soft">
                The assistant that talks to buyers can only propose. One deterministic check decides, and every decision is written to a
                tamper-evident log you can verify.
              </p>
            </div>
            <ul className="m-0 grid list-none gap-4 p-0 sm:grid-cols-2">
              {NEVER.map(([t, b]) => (
                <li key={t} className="rounded-[var(--radius-panel)] border border-line bg-white p-5">
                  <p className="m-0 flex items-center gap-2 font-display text-lg font-bold">
                    <Icon name="close" className="text-rust" />
                    {t}
                  </p>
                  <p className="m-0 mt-2 text-navy-soft">{b}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="bg-navy text-cream">
          <div className="mx-auto grid max-w-7xl gap-10 px-4 py-16 sm:px-8 md:grid-cols-3">
            {(
              [
                [
                  "For buyers",
                  "Request, see exactly what is firm, approve a quote, track every stage, and receive a craft passport for each order.",
                  "orders",
                ],
                [
                  "For makers",
                  "Commit by phone in Kannada, approve every order yourself, report progress with the keypad, and see past prices without anyone seeing yours.",
                  "phone",
                ],
                [
                  "For coordinators",
                  "One board for the cluster: sourcing gaps, who to call, re-plans when someone steps back, and the quality queue.",
                  "board",
                ],
              ] as [string, string, IconName][]
            ).map(([h, b, icon]) => (
              <div key={h}>
                <Icon name={icon} size={28} />
                <h3 className="m-0 mt-3 font-display text-xl font-bold">{h}</h3>
                <p className="m-0 mt-2 text-cream/80">{b}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-8 text-sm text-navy-soft sm:px-8">
        <Logo tone="dark" />
        <p className="m-0">Pilot build. Payments run in sandbox mode. Demo data is synthetic.</p>
      </footer>
    </div>
  );
}
