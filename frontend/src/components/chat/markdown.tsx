"use client";

import ReactMarkdown, { type Components } from "react-markdown";
import rehypeHighlight from "rehype-highlight";
import remarkGfm from "remark-gfm";

import { CodeBlock } from "@/components/chat/code-block";
import { cn } from "@/lib/utils/cn";

interface MarkdownProps {
  children: string;
  className?: string;
}

/**
 * Renders agent-produced markdown with token-based styling.
 *
 * Scope: CommonMark + GitHub Flavored Markdown (tables, strikethrough,
 * task lists, autolinks). HTML passthrough is intentionally disabled —
 * react-markdown's default escapes any `<script>` or raw HTML, which is
 * the right posture for LLM output we don't trust byte-for-byte.
 *
 * Syntax highlighting is deliberately NOT wired up: pulling in highlight.js
 * or shiki would add a dark-theme CSS conflict with our token system.
 * Code blocks render as monospace-on-background — still readable.
 */
export function Markdown({ children, className }: MarkdownProps) {
  return (
    <div className={cn("text-sm leading-relaxed text-text-05", className)}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[
          [rehypeHighlight, { detect: true, ignoreMissing: true }],
        ]}
        components={COMPONENTS}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}

const COMPONENTS: Components = {
  p(props) {
    return (
      <p
        className="whitespace-pre-wrap break-words [&:not(:last-child)]:mb-2"
        {...props}
      />
    );
  },
  h1(props) {
    return (
      <h1
        className="mb-2 mt-4 text-base font-semibold text-text-05 first:mt-0"
        {...props}
      />
    );
  },
  h2(props) {
    return (
      <h2
        className="mb-2 mt-3 text-sm font-semibold text-text-05 first:mt-0"
        {...props}
      />
    );
  },
  h3(props) {
    return (
      <h3
        className="mb-2 mt-3 text-sm font-semibold text-text-05 first:mt-0"
        {...props}
      />
    );
  },
  h4(props) {
    return (
      <h4
        className="mb-1.5 mt-3 text-sm font-semibold text-text-05 first:mt-0"
        {...props}
      />
    );
  },
  ul(props) {
    return <ul className="my-2 ml-5 list-disc space-y-1" {...props} />;
  },
  ol(props) {
    return <ol className="my-2 ml-5 list-decimal space-y-1" {...props} />;
  },
  li(props) {
    return <li className="marker:text-text-01" {...props} />;
  },
  blockquote(props) {
    return (
      <blockquote
        className="my-2 border-l-2 border-border-02 pl-3 text-text-03"
        {...props}
      />
    );
  },
  a({ href, ...props }) {
    const external = typeof href === "string" && /^https?:\/\//.test(href);
    return (
      <a
        href={href}
        target={external ? "_blank" : undefined}
        rel={external ? "noreferrer" : undefined}
        className="text-accent underline underline-offset-2 hover:no-underline"
        {...props}
      />
    );
  },
  strong(props) {
    return <strong className="font-semibold text-text-05" {...props} />;
  },
  em(props) {
    return <em className="italic" {...props} />;
  },
  del(props) {
    return <del className="text-text-03" {...props} />;
  },
  hr(props) {
    return <hr className="my-3 border-border-01" {...props} />;
  },
  pre({ children }) {
    // Delegates the entire block-code layout (frame + language header +
    // copy button) to `CodeBlock`. Inline code is unaffected because
    // react-markdown only calls `pre` for fenced blocks.
    return <CodeBlock>{children}</CodeBlock>;
  },
  code({ className: codeClass, children, ...props }) {
    // react-markdown distinguishes inline vs block code by whether a parent
    // <pre> wraps the element (block codes come with `language-*` classes
    // from fenced blocks; inline codes don't).
    const isBlock =
      typeof codeClass === "string" && codeClass.startsWith("language-");
    if (isBlock) {
      return (
        <code className={cn("font-mono", codeClass)} {...props}>
          {children}
        </code>
      );
    }
    return (
      <code
        className="rounded-sm bg-background px-1 py-0.5 font-mono text-[0.85em] text-text-05 ring-1 ring-border-01"
        {...props}
      >
        {children}
      </code>
    );
  },
  table(props) {
    return (
      <div className="my-2 overflow-x-auto">
        <table className="min-w-full border-collapse text-sm" {...props} />
      </div>
    );
  },
  thead(props) {
    return <thead className="border-b border-border-02" {...props} />;
  },
  tbody(props) {
    return <tbody {...props} />;
  },
  tr(props) {
    return <tr className="border-b border-border-01 last:border-0" {...props} />;
  },
  th(props) {
    return (
      <th
        className="px-2 py-1 text-left text-xs font-semibold uppercase tracking-wide text-text-03"
        {...props}
      />
    );
  },
  td(props) {
    return <td className="px-2 py-1 align-top" {...props} />;
  },
};
