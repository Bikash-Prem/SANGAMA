import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { ArrowRight, Briefcase, Hammer, KeyRound, Shield, Users } from "lucide-react";
import { getMeta, googleSignIn, requestOtp, verifyOtp } from "../../api/endpoints";
import { useAction } from "../../api/useAction";
import { API_BASE } from "../../api/client";
import {
  claimsOf,
  DEV_ACTORS,
  DEV_AUTH_ENABLED,
  DevAuthProvider,
  homeFor,
  OtpAuthProvider,
  ROLES,
  session,
  useSession,
  type Role,
} from "../../auth/session";
import { Button } from "../../components/Button";
import { Input } from "../../components/Field";
import { Card } from "../../components/Card";
import { Wordmark } from "../../components/Wordmark";
import { LanguageSwitch } from "../../components/LanguageSwitch";
import { Banner } from "../../components/Banner";
import { isNative } from "../../native/platform";
import { GoogleButton } from "./GoogleButton";

const ROLE_ICON: Record<Role, typeof Hammer> = { buyer: Briefcase, maker: Hammer, coordinator: Users, admin: Shield };

export default function SignIn() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const next = params.get("next");
  const meta = useQuery({ queryKey: ["meta"], queryFn: ({ signal }) => getMeta(signal) });
  const [login, setLogin] = useState("");
  const [code, setCode] = useState("");
  const [challenge, setChallenge] = useState<{ id: string; channel: string; minutes: number } | null>(null);

  const signedIn = useSession((s) => s.provider);
  // Buyers return to where they were in the shop (cart, checkout); staff only to their own area.
  const safe = next && next.startsWith("/") && !next.startsWith("//") ? next : null;
  const staffArea = (p: string) => ["/maker", "/coordinator", "/admin"].some((a) => p.startsWith(a));
  const landingFor = (role: Role) => (safe && (role === "buyer" ? !staffArea(safe) : safe.startsWith(`/${role}`)) ? safe : homeFor(role));
  const go = (role: Role) => nav(landingFor(role), { replace: true });

  const send = useAction<void, Awaited<ReturnType<typeof requestOtp>>>({
    run: () => requestOtp(login.trim()),
    onSuccess: (c) => setChallenge({ id: c.challenge_id, channel: c.channel, minutes: Math.round(c.expires_in / 60) }),
  });
  const finish = (tok: Awaited<ReturnType<typeof verifyOtp>>) => {
    const c = claimsOf(tok.access_token);
    const role = tok.role as Role;
    session.getState().signIn(new OtpAuthProvider(role, c.maker_id ?? c.sub ?? "", tok.access_token, tok.refresh_token, API_BASE));
    go(role);
  };
  const verify = useAction<void, Awaited<ReturnType<typeof verifyOtp>>>({
    run: () => verifyOtp(challenge!.id, code.trim(), login.trim()),
    onSuccess: finish,
  });
  const google = useAction<string, Awaited<ReturnType<typeof googleSignIn>>>({
    run: (idToken) => googleSignIn(idToken),
    onSuccess: finish,
  });
  // Google refuses its sign-in inside embedded web views, so the Android app keeps phone sign-in only.
  const googleClientId = isNative ? null : meta.data?.google_client_id;
  const devOn = DEV_AUTH_ENABLED && meta.data?.dev_sign_in;
  const only = meta.data?.sign_in?.length === 1 ? meta.data.sign_in[0] : undefined;
  const phoneOnly = only === "phone";
  const emailOnly = only === "email";

  if (signedIn) return <Navigate to={landingFor(signedIn.role)} replace />;

  return (
    <div className="min-h-dvh">
      <a href="#main" className="skip-link">
        {t("common.skip")}
      </a>
      <header className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
        <Wordmark />
        <LanguageSwitch />
      </header>
      <main id="main" tabIndex={-1} className="mx-auto grid max-w-5xl gap-6 px-4 py-10 sm:px-6 md:grid-cols-[1fr_1.1fr] md:py-16">
        <div>
          <h1 className="font-display text-h1 font-semibold text-brand">{t("signin.title")}</h1>
          <p className="mt-3 max-w-md text-ink-muted">
            {t(phoneOnly ? "signin.hintPhone" : emailOnly ? "signin.hintEmail" : "signin.hint")}
          </p>
          <Card className="mt-8">
            <form
              noValidate
              onSubmit={(e) => {
                e.preventDefault();
                if (!challenge) void send.run();
                else void verify.run();
              }}
              className="space-y-4"
            >
              <Input
                label={t(phoneOnly ? "signin.loginPhone" : emailOnly ? "signin.loginEmail" : "signin.login")}
                autoComplete={phoneOnly ? "tel" : emailOnly ? "email" : "username"}
                inputMode={phoneOnly ? "tel" : emailOnly ? "email" : undefined}
                value={login}
                onChange={(e) => setLogin(e.target.value)}
                error={send.fieldErrors.login}
                required
                disabled={!!challenge}
              />
              {challenge && (
                <>
                  <p role="status" className="text-sm text-ink-muted">
                    {t("signin.codeSent", { channel: challenge.channel, minutes: challenge.minutes })}
                  </p>
                  <Input
                    label={t("signin.code")}
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                    error={verify.fieldErrors.code}
                    required
                  />
                </>
              )}
              {(send.error && !Object.keys(send.fieldErrors).length) || verify.error ? (
                <p role="alert" className="text-sm text-danger">
                  {verify.error?.kind === "auth" || verify.error?.status === 400
                    ? "That code did not match. Check it and try again."
                    : (verify.error ?? send.error)?.message}
                </p>
              ) : null}
              <Button
                type="submit"
                icon={<KeyRound aria-hidden className="size-4" />}
                pending={send.pending || verify.pending}
                pendingLabel="Sending…"
                disabledReason={
                  !login.trim() ? "Enter your phone or email first" : challenge && !code.trim() ? "Enter the code first" : null
                }
              >
                {challenge ? t("signin.verify") : t("signin.sendCode")}
              </Button>
            </form>
          </Card>
          {googleClientId && (
            <section aria-labelledby="google-h" className="mt-6 space-y-3">
              <h2 id="google-h" className="text-sm font-semibold text-ink">
                {t("signin.googleTitle")}
              </h2>
              <GoogleButton clientId={googleClientId} onCredential={(tok) => void google.run(tok)} />
              {google.error && (
                <p role="alert" className="text-sm text-danger">
                  {google.error.message}
                </p>
              )}
            </section>
          )}
          <p className="mt-6 text-sm">
            <Link to="/privacy" className="text-ink-muted underline">
              {t("signin.privacy")}
            </Link>
          </p>
        </div>
        {devOn ? (
          <section aria-labelledby="dev-h" className="rounded-lg border border-dashed border-line-strong p-6">
            <h2 id="dev-h" className="text-h3 font-semibold text-ink">
              {t("signin.devTitle")}
            </h2>
            <p className="mt-1 text-sm text-ink-muted">{t("signin.devBody")}</p>
            <ul className="mt-5 grid gap-3 sm:grid-cols-2">
              {ROLES.map((r) => {
                const I = ROLE_ICON[r];
                return (
                  <li key={r}>
                    <button
                      type="button"
                      onClick={() => {
                        session.getState().signIn(new DevAuthProvider(r, DEV_ACTORS[r]));
                        go(r);
                      }}
                      className="group flex h-full w-full items-center gap-3 rounded-md border border-line bg-surface p-4 text-left shadow-sm transition-shadow duration-150 hover:shadow-md"
                    >
                      <span aria-hidden className="grid size-10 place-items-center rounded-full bg-brand-soft text-brand">
                        <I className="size-5" />
                      </span>
                      <span className="flex-1">
                        <span className="block font-semibold text-ink">{t(`common.role.${r}`)}</span>
                        <span className="block font-mono text-xs text-ink-muted">{DEV_ACTORS[r]}</span>
                      </span>
                      <ArrowRight
                        aria-hidden
                        className="size-4 text-ink-muted transition-transform duration-150 group-hover:translate-x-0.5"
                      />
                    </button>
                  </li>
                );
              })}
            </ul>
            {meta.data?.synthetic_data && (
              <Banner variant="synthetic" className="mt-5">
                Demo data. Nothing here is real.
              </Banner>
            )}
          </section>
        ) : meta.isError ? (
          <Banner
            variant="retry"
            action={
              <Button variant="secondary" size="sm" onClick={() => void meta.refetch()}>
                {t("common.retry")}
              </Button>
            }
          >
            Could not reach the server to check sign-in options.
          </Banner>
        ) : null}
      </main>
    </div>
  );
}
