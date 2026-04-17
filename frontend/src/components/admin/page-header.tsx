import type { LucideIcon } from "lucide-react";

interface PageHeaderProps {
  title: string;
  description?: string;
  icon?: LucideIcon;
  action?: React.ReactNode;
}

export function PageHeader({
  title,
  description,
  icon: Icon,
  action,
}: PageHeaderProps) {
  return (
    <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
      <div className="flex items-start gap-3">
        {Icon ? (
          <span className="mt-1 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-(--radius-control) bg-background-tint text-text-05 ring-1 ring-border-01">
            <Icon className="h-4 w-4" aria-hidden />
          </span>
        ) : null}
        <div className="flex min-w-0 flex-col gap-1">
          <h1 className="text-xl font-semibold text-text-05 sm:text-2xl">
            {title}
          </h1>
          {description ? (
            <p className="text-sm text-text-03">{description}</p>
          ) : null}
        </div>
      </div>
      {action ?? null}
    </header>
  );
}
