import { cn } from "@/lib/utils/cn";

interface LogoProps {
  size?: number;
  className?: string;
}

/**
 * Round Table brand mark. A simple round-table-inspired SVG — four seats
 * around a table — that scales to any size and inherits the current text color.
 */
export function Logo({ size = 44, className }: LogoProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 44 44"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={cn("text-accent", className)}
      aria-hidden="true"
    >
      <circle
        cx="22"
        cy="22"
        r="13"
        stroke="currentColor"
        strokeWidth="2.5"
      />
      <circle cx="22" cy="6" r="3.5" fill="currentColor" />
      <circle cx="22" cy="38" r="3.5" fill="currentColor" />
      <circle cx="6" cy="22" r="3.5" fill="currentColor" />
      <circle cx="38" cy="22" r="3.5" fill="currentColor" />
    </svg>
  );
}
