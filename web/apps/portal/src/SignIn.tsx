import { Button, ErrorState, Field, Icon, api, setIdentity, useI18n } from "@sangama/ds";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { messageOf, traceOf } from "./hooks";
import { Logo } from "./Shell";

const home: Record<string, string> = { buyer: "/buyer", coordinator: "/coordinator", admin: "/admin" };

export function SignIn({ devSignIn, synthetic = false }: { devSignIn: boolean; synthetic?: boolean }) {
  const { t } = useI18n();
  const nav = useNavigate();
  const [login, setLogin] = useState("");
  const [code, setCode] = useState("");
  const [challenge, setChallenge] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);

  const send = async () => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api("POST", "/v1/auth/otp", { body: { login } });
      setChallenge(r.challenge_id);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };
  const verify = async () => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api("POST", "/v1/auth/token", { body: { challenge_id: challenge, code, login } });
      setIdentity({ kind: "token", accessToken: r.access_token, refreshToken: r.refresh_token, role: r.role });
      nav(home[r.role] ?? "/");
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };
  const dev = (role: string, actorId: string) => {
    setIdentity({ kind: "dev", role, actorId });
    nav(home[role]);
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <a href="#signin-form" className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:bg-cream focus:p-2">
        Skip to content
      </a>
      <section className="relative hidden flex-col justify-between overflow-hidden bg-navy p-12 text-cream lg:flex">
        <Link to="/" className="no-underline">
          <Logo />
        </Link>
        <div>
          <p className="m-0 max-w-md font-display text-4xl leading-tight font-bold">Every piece signed for, by a maker who chose to.</p>
          <div aria-hidden="true" className="mt-10 flex h-10 max-w-md gap-[3px] overflow-hidden rounded-full">
            {["#A13E26", "#F4702A", "#4A4994", "#47FFAA"].map((c) => (
              <span key={c} className="flex-1" style={{ background: c }} />
            ))}
            <span className="flex-1" style={{ backgroundImage: "repeating-linear-gradient(135deg,#FFF4EF 0 2px,transparent 2px 9px)" }} />
          </div>
          <p className="m-0 mt-3 text-sm text-cream/70">Firm 240 of 300. 60 still being sourced.</p>
        </div>
        <p className="m-0 text-sm text-cream/60">Makers sign in through the maker app or by phone.</p>
      </section>

      <section id="signin-form" className="flex flex-col justify-center px-6 py-12 sm:px-16">
        {synthetic ? <p className="m-0 mb-6 self-start rounded-full bg-cream-deep px-3 py-1 text-sm">{t("app.synthetic")}</p> : null}
        <div className="mb-10 lg:hidden">
          <Link to="/" className="no-underline">
            <Logo tone="dark" />
          </Link>
        </div>
        <div className="w-full max-w-md">
          <h1 className="m-0 font-display text-3xl font-bold">{t("signin.title")}</h1>
          <p className="m-0 mt-2 text-navy-soft">We send a one-time code. No passwords to remember.</p>
          <div className="mt-8 flex flex-col gap-4">
            {!challenge ? (
              <>
                <Field
                  label={t("signin.login")}
                  value={login}
                  onChange={(e) => setLogin(e.target.value)}
                  autoComplete="username"
                  placeholder="you@company.com"
                  onKeyDown={(e) => e.key === "Enter" && login.length >= 5 && send()}
                />
                <Button onClick={send} busy={busy} disabled={login.length < 5}>
                  {t("signin.send")}
                </Button>
              </>
            ) : (
              <>
                <p className="m-0 rounded-[var(--radius-control)] bg-cream-deep px-4 py-3">{t("signin.sent", { login })}</p>
                <Field
                  label={t("signin.code")}
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  onKeyDown={(e) => e.key === "Enter" && code.length === 6 && verify()}
                />
                <Button onClick={verify} busy={busy} disabled={code.length !== 6}>
                  {t("signin.verify")}
                </Button>
                <button
                  type="button"
                  className="min-h-11 self-start font-semibold text-navy underline underline-offset-4"
                  onClick={() => setChallenge(null)}
                >
                  Use a different phone or email
                </button>
              </>
            )}
            {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}
          </div>

          {devSignIn ? (
            <section className="mt-10 rounded-[var(--radius-panel)] border border-dashed border-navy/40 p-5" aria-labelledby="dev-signin">
              <h2 id="dev-signin" className="m-0 flex items-center gap-2 font-display text-lg font-bold">
                <Icon name="spark" size={18} />
                {t("signin.dev")}
              </h2>
              <p className="m-0 mt-1 text-sm text-navy-soft">Only on demo deployments. Explore with synthetic data.</p>
              <div className="mt-4 grid gap-2 sm:grid-cols-3">
                <Button variant="secondary" onClick={() => dev("buyer", "buyer1")}>
                  {t("signin.as", { role: "buyer" })}
                </Button>
                <Button variant="secondary" onClick={() => dev("coordinator", "coord1")}>
                  {t("signin.as", { role: "coordinator" })}
                </Button>
                <Button variant="secondary" onClick={() => dev("admin", "admin1")}>
                  {t("signin.as", { role: "admin" })}
                </Button>
              </div>
            </section>
          ) : null}
        </div>
      </section>
    </div>
  );
}
