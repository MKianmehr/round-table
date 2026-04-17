import Link from "next/link";
import { Plus } from "lucide-react";

import { Card } from "@/components/ui/card";
import { ROUTES } from "@/lib/config";
import type { LlmProviderDescriptor } from "@/types/llm";

interface ProviderCardProps {
  provider: LlmProviderDescriptor;
  addLabel: string;
}

/** Picker card for an available provider. Links into the create-credential
 *  form with the provider pre-selected via `?provider=`. */
export function ProviderCard({ provider, addLabel }: ProviderCardProps) {
  const href = `${ROUTES.createLlmCredential}?provider=${provider.name}`;
  return (
    <Link
      href={href}
      className="block rounded-(--radius-card) focus:outline-none focus:ring-2 focus:ring-accent/30"
    >
      <Card variant="dashed" interactive>
        <div className="flex items-center gap-3">
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-(--radius-control) bg-background text-text-03 ring-1 ring-border-01">
            <Plus className="h-4 w-4" aria-hidden />
          </span>
          <span className="text-sm font-semibold text-text-05">
            {addLabel} {provider.display_name}
          </span>
        </div>
      </Card>
    </Link>
  );
}
