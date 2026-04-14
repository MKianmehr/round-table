import { cn } from "@/lib/utils/cn";

interface FormFieldProps {
  label: string;
  htmlFor: string;
  error?: string;
  children: React.ReactNode;
  className?: string;
}

/**
 * Label + control + error-message wrapper. Shapes the Onyx form-field
 * rhythm (label on top in muted weight, control flush, red error below).
 *
 * Callers pass the control as `children` and wire `aria-describedby` manually
 * (or rely on the label/input pairing via `htmlFor`).
 */
export function FormField({
  label,
  htmlFor,
  error,
  children,
  className,
}: FormFieldProps) {
  return (
    <div className={cn("flex w-full flex-col gap-1.5", className)}>
      <label
        htmlFor={htmlFor}
        className="text-sm font-medium text-text-05"
      >
        {label}
      </label>
      {children}
      {error ? (
        <p id={`${htmlFor}-error`} className="text-xs text-error" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
