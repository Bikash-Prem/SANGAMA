import { forwardRef, useId, type InputHTMLAttributes, type ReactNode, type TextareaHTMLAttributes } from "react";
import { AlertCircle } from "lucide-react";
import * as Sel from "@radix-ui/react-select";
import { Check, ChevronsUpDown } from "lucide-react";
import { cn } from "../lib/cn";

type FieldShell = { label: ReactNode; helper?: ReactNode; error?: string | null; required?: boolean; className?: string };

export function Field({ label, helper, error, required, className, children, id }: FieldShell & { id: string; children: ReactNode }) {
  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <label htmlFor={id} className="text-sm font-semibold text-ink">
        {label}
        {required && <span className="font-normal text-ink-muted"> (required)</span>}
      </label>
      {children}
      {helper && !error && (
        <p id={`${id}-help`} className="text-sm text-ink-muted">
          {helper}
        </p>
      )}
      {error && (
        <p id={`${id}-err`} className="flex items-center gap-1.5 text-sm text-danger">
          <AlertCircle aria-hidden className="size-4 shrink-0" />
          {error}
        </p>
      )}
    </div>
  );
}

export const controlClass =
  "h-11 w-full rounded-sm border border-line-strong bg-surface px-3 text-body text-ink placeholder:text-ink-muted transition-colors duration-150 hover:border-ink-muted focus-visible:border-brand aria-[invalid=true]:border-2 aria-[invalid=true]:border-danger disabled:bg-surface-sunken disabled:text-ink-disabled";

type InputProps = Omit<InputHTMLAttributes<HTMLInputElement>, "size"> & FieldShell & { suffix?: ReactNode; inputClassName?: string };

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { label, helper, error, required, className, suffix, inputClassName, id: idProp, ...rest },
  ref,
) {
  const auto = useId();
  const id = idProp ?? auto;
  const describedBy = [error ? `${id}-err` : null, helper && !error ? `${id}-help` : null].filter(Boolean).join(" ") || undefined;
  return (
    <Field id={id} label={label} helper={helper} error={error} required={required} className={className}>
      <div className="relative">
        <input
          ref={ref}
          id={id}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          aria-required={required || undefined}
          className={cn(controlClass, suffix && "pr-14", rest.inputMode === "numeric" && "tabular-nums", inputClassName)}
          {...rest}
        />
        {suffix && (
          <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-sm text-ink-muted">{suffix}</span>
        )}
      </div>
    </Field>
  );
});

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement> & FieldShell>(function Textarea(
  { label, helper, error, required, className, id: idProp, ...rest },
  ref,
) {
  const auto = useId();
  const id = idProp ?? auto;
  return (
    <Field id={id} label={label} helper={helper} error={error} required={required} className={className}>
      <textarea
        ref={ref}
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-err` : helper ? `${id}-help` : undefined}
        className={cn(controlClass, "h-auto min-h-24 py-2.5")}
        {...rest}
      />
    </Field>
  );
});

export type Option = { value: string; label: ReactNode; disabled?: boolean };

export function Select({
  label,
  helper,
  error,
  required,
  className,
  value,
  onValueChange,
  options,
  placeholder,
  name,
}: FieldShell & { value?: string; onValueChange: (v: string) => void; options: Option[]; placeholder?: string; name?: string }) {
  const id = useId();
  return (
    <Field id={id} label={label} helper={helper} error={error} required={required} className={className}>
      <Sel.Root value={value} onValueChange={onValueChange} name={name}>
        <Sel.Trigger
          id={id}
          aria-invalid={error ? true : undefined}
          className={cn(controlClass, "flex items-center justify-between text-left data-[placeholder]:text-ink-muted")}
        >
          <Sel.Value placeholder={placeholder} />
          <Sel.Icon>
            <ChevronsUpDown aria-hidden className="size-4 text-ink-muted" />
          </Sel.Icon>
        </Sel.Trigger>
        <Sel.Portal>
          <Sel.Content
            position="popper"
            sideOffset={4}
            className="z-50 min-w-[var(--radix-select-trigger-width)] rounded-md border border-line bg-surface-raised p-1 shadow-md"
          >
            <Sel.Viewport>
              {options.map((o) => (
                <Sel.Item
                  key={o.value}
                  value={o.value}
                  disabled={o.disabled}
                  className="flex h-10 cursor-pointer items-center justify-between gap-2 rounded-sm px-3 text-body text-ink outline-none data-[disabled]:text-ink-disabled data-[highlighted]:bg-surface-sunken data-[state=checked]:bg-brand-soft"
                >
                  <Sel.ItemText>{o.label}</Sel.ItemText>
                  <Sel.ItemIndicator>
                    <Check aria-hidden className="size-4 text-brand" />
                  </Sel.ItemIndicator>
                </Sel.Item>
              ))}
            </Sel.Viewport>
          </Sel.Content>
        </Sel.Portal>
      </Sel.Root>
    </Field>
  );
}
