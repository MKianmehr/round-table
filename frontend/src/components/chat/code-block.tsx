"use client";

import { Check, Copy } from "lucide-react";
import { isValidElement, useState, type ReactNode } from "react";

import { IconButton } from "@/components/ui/icon-button";
import { cn } from "@/lib/utils/cn";

interface CodeBlockProps {
  children: ReactNode;
  className?: string;
}

/**
 * Replaces the default `<pre>` rendering inside markdown output: wraps the
 * code in a bordered container with a tiny header showing the language
 * (when we can infer it from `language-*` classes that remark emits) and a
 * copy-to-clipboard button. Only used for fenced / block code — inline
 * code passes through `code` unchanged.
 */
export function CodeBlock({ children, className }: CodeBlockProps) {
  const text = extractText(children);
  const language = extractLanguage(children);

  return (
    <div className="my-2 overflow-hidden rounded-(--radius-control) border border-border-01 bg-background">
      <div className="flex items-center justify-between border-b border-border-01 px-3 py-1">
        <span className="font-mono text-[10px] uppercase tracking-wide text-text-01">
          {language ?? "text"}
        </span>
        <CopyButton text={text} />
      </div>
      <pre
        className={cn(
          "overflow-x-auto p-3 font-mono text-xs leading-relaxed text-text-05",
          className,
        )}
      >
        {children}
      </pre>
    </div>
  );
}

interface CopyButtonProps {
  text: string;
}

function CopyButton({ text }: CopyButtonProps) {
  const [copied, setCopied] = useState(false);

  const onClick = async () => {
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch (err) {
      console.warn("[chat] clipboard write failed", err);
    }
  };

  return (
    <IconButton
      aria-label={copied ? "Copied" : "Copy code"}
      icon={copied ? Check : Copy}
      size="sm"
      onClick={onClick}
      className={cn(
        "h-6 w-6",
        copied && "text-success hover:bg-transparent hover:text-success",
      )}
    />
  );
}

// ── text extraction helpers ────────────────────────────────────────────

/** Recursively concatenate all string/number leaves under a React node.
 *  Used to recover the raw code text that would otherwise be hidden behind
 *  the rendered tree (react-markdown wraps code in a `<code>` element). */
function extractText(node: ReactNode): string {
  if (node == null || node === false || node === true) return "";
  if (typeof node === "string" || typeof node === "number") {
    return String(node);
  }
  if (Array.isArray(node)) return node.map(extractText).join("");
  if (isValidElement(node)) {
    const children = (node.props as { children?: ReactNode }).children;
    return extractText(children);
  }
  return "";
}

/** Walk the subtree to find the first `language-*` classname that remark
 *  attaches to fenced code blocks. Returns e.g. `"ts"`, `"python"`, or null. */
function extractLanguage(node: ReactNode): string | null {
  if (isValidElement(node)) {
    const className = (node.props as { className?: string }).className;
    if (typeof className === "string") {
      const match = className.match(/language-(\S+)/);
      if (match) return match[1];
    }
    const children = (node.props as { children?: ReactNode }).children;
    return extractLanguage(children);
  }
  if (Array.isArray(node)) {
    for (const c of node) {
      const lang = extractLanguage(c);
      if (lang) return lang;
    }
  }
  return null;
}
