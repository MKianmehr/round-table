import { cn } from "@/lib/utils/cn";

type AvatarSize = "xs" | "sm" | "md";

interface AgentAvatarProps {
  name: string;
  icon?: string | null;
  size?: AvatarSize;
  className?: string;
}

const SIZE_CLASSES: Record<AvatarSize, string> = {
  xs: "h-5 w-5 text-[10px]",
  sm: "h-7 w-7 text-xs",
  md: "h-10 w-10 text-base",
};

/** Small circular/rounded-square avatar. Mirrors the look used by
 *  `AgentCard` so the chat surface and admin surface speak the same
 *  visual language. */
export function AgentAvatar({
  name,
  icon,
  size = "sm",
  className,
}: AgentAvatarProps) {
  const fallback = name.trim().charAt(0).toUpperCase() || "·";
  return (
    <span
      aria-hidden
      className={cn(
        "inline-flex shrink-0 items-center justify-center rounded-(--radius-control) bg-background font-semibold text-text-05 ring-1 ring-border-01",
        SIZE_CLASSES[size],
        className,
      )}
    >
      {icon ? icon : fallback}
    </span>
  );
}
