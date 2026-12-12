import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

const SRC = "https://accounts.google.com/gsi/client";

type GoogleId = {
  initialize(o: { client_id: string; callback: (r: { credential: string }) => void }): void;
  renderButton(el: HTMLElement, o: Record<string, unknown>): void;
};
const googleId = () => (window as unknown as { google?: { accounts: { id: GoogleId } } }).google?.accounts.id;

/** Loaded only on the sign-in page, so no other screen talks to Google. */
function loadScript(): Promise<void> {
  if (googleId()) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = SRC;
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => {
      s.remove(); // so a later visit can try again
      reject(new Error("gsi"));
    };
    document.head.appendChild(s);
  });
}

export function GoogleButton({ clientId, onCredential }: { clientId: string; onCredential: (idToken: string) => void }) {
  const { t, i18n } = useTranslation();
  const box = useRef<HTMLDivElement>(null);
  const handler = useRef(onCredential);
  handler.current = onCredential;
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    loadScript().then(
      () => {
        const id = googleId();
        if (!live || !id || !box.current) return;
        id.initialize({ client_id: clientId, callback: (r) => handler.current(r.credential) });
        box.current.replaceChildren();
        id.renderButton(box.current, { theme: "outline", size: "large", text: "continue_with", width: 280, locale: i18n.language });
      },
      () => live && setFailed(true),
    );
    return () => {
      live = false;
    };
  }, [clientId, i18n.language]);

  if (failed) return <p className="text-sm text-ink-muted">{t("signin.googleUnavailable")}</p>;
  return <div ref={box} className="min-h-11" />;
}
