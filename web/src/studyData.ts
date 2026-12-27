import history from "./evidence/history.json";
import replay from "./evidence/replay.json";

const notes: Record<number, [string, string, string]> = {
  34967: [
    "Grouping before HAVING",
    "Query compiler",
    "SQLite before 3.39 needs a GROUP BY clause for this aggregate query. Django supplies a constant when the query has no grouping key.",
  ],
  35444: [
    "Ordered aggregates",
    "Query compiler",
    "SQLite cannot order rows inside an aggregate before 3.44. Enabling the feature early makes Django emit SQL the engine rejects.",
  ],
  35842: [
    "Quoted JSON keys",
    "Test exclusion",
    "Older engines cannot look up JSON keys containing escaped double quotes. Removing the exclusion exposes a failing test. This rule controls coverage, not production queries.",
  ],
  32502: [
    "Native column removal",
    "Schema migrations",
    "Django rebuilt tables on older engines. Its 3.35.5 cutoff accounts for a fix after DROP COLUMN first shipped. Restrictions on indexed fields still apply.",
  ],
  32501: [
    "INSERT returning values",
    "Bulk inserts",
    "Before 3.35, SQLite cannot return generated values directly from INSERT. Without the check, even test database setup fails on 3.31.1.",
  ],
};
export const evidence = { history, replay };
export const cases = replay
  .map((r) => {
    const link = (kind: string) =>
      history.find((h) =>
        h.changes.some(
          (c) =>
            c.path === r.path &&
            c.expression === r.expression &&
            c.kind === kind,
        ),
      );
    const source = link("added")!;
    const retirement = link("removed");
    const [title, area, reason] = notes[source.ticket];
    const affected = r.runs.find((x) => x.removal.failures.length);
    const verdict = retirement ? "Retired" : affected ? "Keep" : "Inconclusive";
    return { ...r, source, retirement, title, area, reason, verdict, affected };
  })
  .sort((a, b) => Number(!!a.retirement) - Number(!!b.retirement));
