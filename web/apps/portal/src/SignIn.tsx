import { Button, ErrorState, Field, api, setIdentity, useI18n } from "@sangama/ds";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { messageOf, traceOf } from "./hooks";

const home: Record<string, string> = { buyer: "/buyer", coordinator: "/coordinator", admin: "/admin" };

export function SignIn({ devSignIn }: { devSignIn: boolean }) {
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
    <div className="grid gap-10 md:grid-cols-2">
      <section className="flex max-w-md flex-col gap-4">
        <h1>{t("signin.title")}</h1>
        {!challenge ? (
          <>
            <Field label={t("signin.login")} value={login} onChange={(e) => setLogin(e.target.value)} autoComplete="username" />
            <Button onClick={send} busy={busy} disabled={login.length < 5}>
              {t("signin.send")}
            </Button>
          </>
        ) : (
          <>
            <p className="m-0">{t("signin.sent", { login })}</p>
            <Field
              label={t("signin.code")}
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              inputMode="numeric"
              autoComplete="one-time-code"
            />
            <Button onClick={verify} busy={busy} disabled={code.length !== 6}>
              {t("signin.verify")}
            </Button>
          </>
        )}
        {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}
      </section>
      {devSignIn ? (
        <section className="flex max-w-md flex-col gap-3 border-l-4 border-navy pl-4" aria-labelledby="dev-signin">
          <h2 id="dev-signin">{t("signin.dev")}</h2>
          <Button variant="secondary" onClick={() => dev("buyer", "buyer1")}>
            {t("signin.as", { role: "buyer" })}
          </Button>
          <Button variant="secondary" onClick={() => dev("coordinator", "coord1")}>
            {t("signin.as", { role: "coordinator" })}
          </Button>
          <Button variant="secondary" onClick={() => dev("admin", "admin1")}>
            {t("signin.as", { role: "admin" })}
          </Button>
        </section>
      ) : null}
    </div>
  );
}
