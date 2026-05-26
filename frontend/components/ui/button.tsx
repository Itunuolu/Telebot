import * as React from "react";

import { cn } from "@/lib/utils";

type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "outline" | "danger" | "ghost";
  size?: "sm" | "md";
};

export function Button({ className, variant = "primary", size = "md", ...props }: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-md font-medium transition disabled:pointer-events-none disabled:opacity-50",
        size === "sm" ? "h-8 px-3 text-sm" : "h-10 px-4 text-sm",
        variant === "primary" && "bg-primary text-primary-foreground hover:brightness-95",
        variant === "secondary" && "bg-muted text-foreground hover:bg-border",
        variant === "outline" && "border border-border bg-card hover:bg-muted",
        variant === "danger" && "bg-danger text-white hover:brightness-95",
        variant === "ghost" && "hover:bg-muted",
        className
      )}
      {...props}
    />
  );
}

