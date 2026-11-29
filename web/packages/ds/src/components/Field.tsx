import { useId, type InputHTMLAttributes, type ReactNode } from "react";

export type FieldProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  hint?: ReactNode;
  error?: string;
};

/** Label above, hint below, error tied to the input with aria-describedby. */
export function Field({ label, hint, error, id, className = "", ...rest }: FieldProps) {
  const auto = useId();
  const inputId = id ?? auto;
  const hintId = `${inputId}-hint`;
  const errId = `${inputId}-err`;
  const described = [hint ? hintId : null, error ? errId : null].filter(Boolean).join(" ") || undefined;
  return (
    <div className={`flex flex-col gap-1 ${className}`}>
      <label htmlFor={inputId} className="font-semibold">
        {label}
      </label>
      <input
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={described}
        className={`min-h-[var(--size-touch)] rounded-[var(--radius-control)] border-2 bg-white px-3 text-lg text-navy ${error ? "border-rust" : "border-navy/40 focus:border-navy"}`}
        {...rest}
      />
      {hint ? (
        <p id={hintId} className="m-0 text-sm text-navy-soft">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={errId} role="alert" className="m-0 text-sm font-semibold text-rust">
          {error}
        </p>
      ) : null}
    </div>
  );
}
