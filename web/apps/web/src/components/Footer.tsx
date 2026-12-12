import { Link } from "react-router-dom";
import { LanguageSwitch } from "./LanguageSwitch";
import { DEV_AUTH_ENABLED } from "../auth/session";

export function Footer() {
  return (
    <footer className="mt-16 bg-surface-sunken">
      <div className="lathe-divider h-6" aria-hidden />
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-12 text-sm text-ink-muted sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
        <div>
          <p className="font-display text-[20px] font-semibold text-brand">SANGAMA</p>
          <p className="mt-2">One order. Many hands. Every quote is checked against capacity makers signed for.</p>
        </div>
        <div>
          <p className="font-semibold text-ink">Product</p>
          <ul className="mt-2 space-y-1.5">
            <li>
              <Link className="text-ink hover:underline" to="/#how">
                How it works
              </Link>
            </li>
            {DEV_AUTH_ENABLED && (
              <li>
                <Link className="text-ink hover:underline" to="/demo">
                  Run the demo
                </Link>
              </li>
            )}
            <li>
              <Link className="text-ink hover:underline" to="/signin">
                Sign in
              </Link>
            </li>
          </ul>
        </div>
        <div>
          <p className="font-semibold text-ink">Privacy</p>
          <ul className="mt-2 space-y-1.5">
            <li>Makers' prices stay private.</li>
            <li>Consent recorded under the DPDP Act, 2023.</li>
            <li>Data requests go to the cluster admin.</li>
          </ul>
        </div>
        <div>
          <p className="font-semibold text-ink">Language</p>
          <div className="mt-2">
            <LanguageSwitch />
          </div>
          <p className="mt-4">Pilot: Channapatna. Payments run in sandbox mode.</p>
        </div>
      </div>
    </footer>
  );
}
