import { Badge, statusTone } from "@/components/ui/badge";

export function StatusBadge({ status }: { status?: string | null }) {
  return <Badge tone={statusTone(status)}>{status || "unknown"}</Badge>;
}

