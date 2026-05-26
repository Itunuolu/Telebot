import { cn } from "@/lib/utils";

type BadgeProps = {
  children: React.ReactNode;
  tone?: "neutral" | "success" | "danger" | "warning" | "info";
  className?: string;
};

export function Badge({ children, tone = "neutral", className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2 py-1 text-xs font-medium",
        tone === "neutral" && "bg-muted text-muted-foreground",
        tone === "success" && "bg-emerald-50 text-emerald-700",
        tone === "danger" && "bg-red-50 text-red-700",
        tone === "warning" && "bg-amber-50 text-amber-700",
        tone === "info" && "bg-cyan-50 text-cyan-700",
        className
      )}
    >
      {children}
    </span>
  );
}

export function statusTone(status?: string | null): BadgeProps["tone"] {
  if (!status) return "neutral";
  if (["executed", "open", "closed", "success", "active"].includes(status)) return "success";
  if (["rejected", "failed"].includes(status)) return "danger";
  if (["pending", "received", "parsed"].includes(status)) return "warning";
  return "info";
}

