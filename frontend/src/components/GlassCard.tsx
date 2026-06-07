import { PropsWithChildren } from "react";
import clsx from "clsx";

type GlassCardProps = PropsWithChildren<{
  className?: string;
}>;

export function GlassCard({ children, className }: GlassCardProps) {
  return (
    <section
      className={clsx(
        "rounded-3xl border border-white/12 bg-white/8 p-5 shadow-glass backdrop-blur-2xl transition duration-300 hover:border-white/20 hover:bg-white/10",
        className,
      )}
    >
      {children}
    </section>
  );
}
