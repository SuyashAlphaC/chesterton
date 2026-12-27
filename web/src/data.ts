export type Rule = {
  id: string;
  vendor: string;
  title: string;
  signal: string;
  status: string;
  source: string;
  ref: string;
  excerpt: string;
  reason: string;
  predicate: string;
  owner: string;
  change: string;
  why: string;
  change_date: string;
  end: string;
  weeks: { received: number; hits: number }[];
  historic: number;
  hits: number;
  paid_hits: number;
  release_upper: number | null;
  received: number;
  unsafe: number;
  changed: number;
  unknown: number;
  weekly_minutes: number;
  minutes: number;
  upper: number | null;
  day_upper: number | null;
  complete: boolean;
  injected: boolean;
  snapshot: string;
  version: number;
};
export type Trace = {
  id: string;
  day: string;
  current: string;
  before: string;
  after: string;
  unsafe: boolean;
  finding: string | null;
  match: boolean;
};
export type Inventory = {
  rules: Rule[];
  events: {
    rule: string;
    actor: string;
    action: string;
    at: string;
    version: number;
    snapshot: string;
    evidence: Pick<
      Rule,
      | "received"
      | "hits"
      | "unsafe"
      | "changed"
      | "upper"
      | "weekly_minutes"
      | "owner"
      | "why"
    >;
  }[];
  demo_accounts: Record<string, string>;
};
export const workspace = (localStorage.chesterton ||= crypto.randomUUID());
export const hours = (min: number) => (min / 60).toFixed(1);
export const bound = (r: Rule) =>
  r.upper === null ? "—" : (100 * r.upper).toFixed(3) + "%";
export async function api<T>(path: string, body?: object): Promise<T> {
  const res = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: { "X-Workspace": workspace, "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw Error((await res.json()).detail || "Request failed");
  return res.json();
}
export function download(name: string, data: unknown) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  a.download = name + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
