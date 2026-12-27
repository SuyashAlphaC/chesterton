import { useState } from "react";
import {
  BookOpen,
  ArrowUpRight,
  Database,
  Download,
  GitMerge,
  ShieldCheck,
  Layers,
  ChevronRight,
} from "lucide-react";
import { cases, evidence } from "./studyData";
import { download } from "./data";
import "./study.css";

const repo = "https://github.com/django/django";
const kept = cases.filter((c) => c.verdict === "Keep").length;
const retired = cases.filter((c) => c.verdict === "Retired").length;
type Rule = (typeof cases)[number];
type Run = Rule["runs"][number]["removal"];

function Outcome({ run }: { run: Run }) {
  if ("phase" in run && run.phase === "setup")
    return <b className="danger">Setup error</b>;
  if (run.failures.length)
    return (
      <b className="danger">
        {run.failures.length} failure{run.failures.length === 1 ? "" : "s"}
      </b>
    );
  if (run.tests === run.skipped) return <span>Skipped</span>;
  return <span className="passed">{run.tests - run.skipped} passed</span>;
}

function Report({ rule: r }: { rule: Rule }) {
  const [modern, setModern] = useState(false);
  const failures = r.affected?.removal;
  const active = r.runs.filter((row) => !modern || row.engine === "3.47.2");
  return (
    <article className="report" aria-live="polite">
      <div className="split">
        <span className="kicker">{r.area}</span>
        <a
          href={repo + "/blob/" + r.revision + "/" + r.path + "#L" + r.line}
          target="_blank"
          rel="noreferrer"
        >
          {r.path.split("/").at(-1)} · L{r.line}
          <ArrowUpRight />
        </a>
      </div>
      <h2>{r.title}</h2>
      <p>{r.reason}</p>
      <code>{r.expression}</code>
      <div className="split replay-head">
        <h3>Removal replay</h3>
        <label>
          <input
            type="checkbox"
            checked={modern}
            onChange={(e) => setModern(e.target.checked)}
          />
          3.47.2 only
        </label>
      </div>
      <table aria-label="SQLite replay">
        <thead>
          <tr>
            <th>SQLite</th>
            <th>Baseline</th>
            <th>Without check</th>
          </tr>
        </thead>
        <tbody>
          {active.map((row) => (
            <tr key={row.engine}>
              <td>{row.engine}</td>
              <td>
                <Outcome run={row.baseline} />
              </td>
              <td>
                <Outcome run={row.removal} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className={"finding " + (modern ? "warn" : "")}>
        {modern
          ? "This single version passes. It already runs the modern branch, so this result cannot establish safety on older versions."
          : r.retirement
            ? "Django raised its minimum from SQLite 3.31 to 3.37. The failing 3.31.1 case fell outside support, and maintainers removed the check."
            : "Keep this check. Removal fails on SQLite " +
              r.affected?.engine +
              ", within this revision’s supported range."}
      </p>
      {!modern && failures && (
        <details>
          <summary>Inspect failure · {r.affected?.engine}</summary>
          <code>
            {[...(failures.errors ?? []), ...new Set(failures.failures)].join(
              "\n",
            )}
          </code>
          <small>
            Repeated failures of one test can represent different subtests.
          </small>
        </details>
      )}
      <details>
        <summary>Test scope and skips</summary>
        <p>
          Chesterton forced the comparison to {String(r.modern)} in a disposable
          copy of Django {r.revision.slice(0, 8)}. The declared minimum was
          SQLite {r.floor.join(".")}. Only the following test labels ran.
        </p>
        <code>{r.suite}</code>
        {active.map((row) => (
          <p key={row.engine}>
            {row.engine} · {row.baseline.tests} baseline tests,{" "}
            {row.baseline.skipped} skipped.{" "}
            {"phase" in row.removal && row.removal.phase === "setup"
              ? "Removal failed before tests ran."
              : row.removal.tests +
                " tests after removal, " +
                row.removal.skipped +
                " skipped."}
          </p>
        ))}
      </details>
      <div className="links">
        <a href={"https://code.djangoproject.com/ticket/" + r.source.ticket}>
          Ticket #{r.source.ticket}
        </a>
        <a href={repo + "/pull/" + r.source.pull}>PR #{r.source.pull}</a>
        <a href={repo + "/commit/" + r.source.commit}>Added {r.source.date}</a>
        {r.retirement && (
          <a href={repo + "/pull/" + r.retirement.pull}>
            Retired in #{r.retirement.pull}
          </a>
        )}
      </div>
    </article>
  );
}

export default function Study() {
  const [r, select] = useState(cases[0]);
  return (
    <section className="study">
      <div className="heading">
        <div>
          <div className="kicker">
            <Database />
            Django / SQLite backend
          </div>
          <h1>Rule inventory</h1>
        </div>
        <div className="inline">
          <a href="https://github.com/SuyashAlphaC/chesterton/tree/main/research">
            <BookOpen />
            Method
          </a>
          <button
            className="primary"
            onClick={() => download("django-sqlite", evidence)}
          >
            <Download />
            Export evidence
          </button>
        </div>
      </div>
      <section className="summary">
        <div>
          <label>
            <Layers />
            Rules traced
          </label>
          <strong>{cases.length}</strong>
        </div>
        <div>
          <label>
            <ShieldCheck />
            Still required
          </label>
          <strong>{kept}</strong>
        </div>
        <div>
          <label>
            <GitMerge />
            Retired upstream
          </label>
          <strong>{retired}</strong>
        </div>
      </section>
      <div className="study-grid">
        <section className="guard-list">
          <h3>Compatibility checks</h3>
          {cases.map((c) => (
            <button
              key={c.source.ticket}
              aria-pressed={r === c}
              onClick={() => select(c)}
            >
              <span>
                <b>{c.title}</b>
                <small>SQLite &lt; {c.threshold.join(".")}</small>
              </span>
              <span className={"status " + c.verdict}>
                <i />
                {c.verdict}
              </span>
              <ChevronRight />
            </button>
          ))}
          <p className="note">
            Recorded from Django’s own tests. The two historical cases use the
            revision before the support change. The invoice sandbox uses
            synthetic data.
          </p>
        </section>
        <Report key={r.source.ticket} rule={r} />
      </div>
    </section>
  );
}
