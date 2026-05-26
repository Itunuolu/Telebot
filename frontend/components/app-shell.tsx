"use client";

import {
  Activity,
  BarChart3,
  Bot,
  CreditCard,
  LogOut,
  RadioTower,
  Settings,
  ShieldCheck
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { clearToken, getToken } from "@/lib/auth";
import { cn } from "@/lib/utils";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: BarChart3 },
  { href: "/signals", label: "Signals", icon: RadioTower },
  { href: "/trades", label: "Trades", icon: Activity },
  { href: "/settings/risk", label: "Risk", icon: ShieldCheck },
  { href: "/settings/telegram", label: "Telegram", icon: Bot },
  { href: "/settings/trading-account", label: "Account", icon: CreditCard }
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setReady(true);
  }, [router]);

  if (!ready) return null;

  return (
    <div className="min-h-screen bg-background">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-border bg-card p-4 lg:block">
        <Link href="/dashboard" className="mb-8 flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Settings size={18} />
          </div>
          <div>
            <div className="font-semibold">SignalFlow</div>
            <div className="text-xs text-muted-foreground">Mock execution MVP</div>
          </div>
        </Link>
        <nav className="space-y-1">
          {nav.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm text-muted-foreground transition hover:bg-muted hover:text-foreground",
                  active && "bg-muted text-foreground"
                )}
              >
                <Icon size={17} />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <Button
          variant="ghost"
          className="absolute bottom-4 left-4 right-4 justify-start"
          onClick={() => {
            clearToken();
            router.replace("/login");
          }}
        >
          <LogOut size={16} />
          Sign out
        </Button>
      </aside>
      <header className="sticky top-0 z-10 border-b border-border bg-card/95 px-4 py-3 backdrop-blur lg:hidden">
        <div className="flex items-center justify-between">
          <Link href="/dashboard" className="font-semibold">SignalFlow</Link>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              clearToken();
              router.replace("/login");
            }}
          >
            <LogOut size={16} />
          </Button>
        </div>
        <nav className="mt-3 flex gap-2 overflow-x-auto pb-1">
          {nav.map((item) => (
            <Link key={item.href} href={item.href} className="rounded-md bg-muted px-3 py-2 text-xs">
              {item.label}
            </Link>
          ))}
        </nav>
      </header>
      <main className="px-4 py-6 lg:ml-64 lg:px-8">{children}</main>
    </div>
  );
}

