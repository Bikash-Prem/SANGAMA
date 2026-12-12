import { Wordmark } from "../../components/Wordmark";

/** Public privacy page (linked from sign-in and from Google's consent screen). Keep it true to the code. */
const SECTIONS: [string, string[]][] = [
  [
    "What this is",
    [
      "SANGAMA is a demonstration. The makers, orders and prices you see are synthetic, payments are a sandbox and no real money moves. Please do not enter anything sensitive.",
    ],
  ],
  [
    "What we collect",
    [
      "If you sign in with Google: your email address and, for a work or college account, its domain. We do not store your name or photo, and we get no access to your Gmail, Drive or contacts.",
      "If you sign in by phone: your mobile number.",
      "What you do in the app, such as the orders you request.",
    ],
  ],
  [
    "Why",
    ["To sign you in, show you your own orders and protect the service from abuse. We do not sell your data or use it for advertising."],
  ],
  [
    "Where it is kept",
    [
      "The service is hosted by Render in Singapore. Email addresses and phone numbers are stored encrypted.",
      "This demonstration keeps its database in memory, so accounts and orders are erased when the service restarts. Server logs kept by the host may include technical details such as your IP address.",
      "Your browser keeps your sign-in session. The sign-in page loads Google's sign-in script, which is covered by Google's own privacy policy.",
    ],
  ],
  [
    "Your choices",
    ["You can ask for your data to be seen, corrected or deleted by writing to the support email shown on the Google sign-in screen."],
  ],
];

export default function PrivacyPolicy() {
  return (
    <div className="min-h-dvh">
      <header className="mx-auto flex h-16 max-w-2xl items-center px-4 sm:px-6">
        <Wordmark />
      </header>
      <main id="main" tabIndex={-1} lang="en" className="mx-auto max-w-2xl px-4 py-10 sm:px-6">
        <h1 className="font-display text-h1 font-semibold text-brand">Privacy policy</h1>
        {SECTIONS.map(([title, paragraphs]) => (
          <section key={title} className="mt-8">
            <h2 className="text-h3 font-semibold text-ink">{title}</h2>
            {paragraphs.map((p) => (
              <p key={p} className="mt-3 text-ink-muted">
                {p}
              </p>
            ))}
          </section>
        ))}
      </main>
    </div>
  );
}
