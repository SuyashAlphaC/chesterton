import { useState, useEffect, useRef, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  ShieldCheck,
  Clock3,
  Search,
  ArrowUpDown,
  History,
  FlaskConical,
  BookOpen,
  SlidersHorizontal,
  Download,
  ChevronRight,
  Copy,
  ReceiptText,
  Landmark,
  FileCheck2,
  Calculator,
  Coins,
  X,
  ArrowRight,
  Undo2,
  LockKeyhole,
  ListFilter,
  Code2,
  MessageSquare,
  Ticket,
  UserRoundCheck,
  Play,
  CircleHelp,
} from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource-variable/newsreader";
import "./style.css";
import Study from "./Study";
import {
  api,
  bound,
  hours,
  download,
  type Rule,
  type Inventory,
  type Trace,
} from "./data";

const tabs = [
  "All rules",
  "Candidate",
  "Keep",
  "Inconclusive",
  "Blocked",
  "Retired",
];
const sources: Record<string, typeof Code2> = {
  Code: Code2,
  Ticket,
  Chat: MessageSquare,
  Override: UserRoundCheck,
};
const pages = [
  "Invoice sandbox",
  "Shadow replay",
  "Audit log",
  "Rule inventory",
];
function Status({ value }: { value: string }) {
  return (
    <span className={"status " + value}>
      <i />
      {value}
    </span>
  );
}
function Person({ name }: { name: string }) {
  return (
    <span className="person">
      <b className={"avatar " + name.split(" ")[0]}>
        {name.split(" ").map((x) => x[0])}
      </b>
      {name}
    </span>
  );
}
function Chart({ rule: r, large = false }: { rule: Rule; large?: boolean }) {
  const max = Math.max(...r.weeks.map((w) => w.hits), 1);
  return (
    <div
      className={"chart " + (large ? "large" : "")}
      role="img"
      aria-label={r.historic + " hits before, " + r.hits + " after"}
    >
      {r.weeks.map((w, i) => (
        <div
          key={i}
          className={i >= 4 ? "post" : ""}
          title={
            "Week " +
            (i + 1) +
            " · " +
            w.hits +
            " hits / " +
            w.received +
            " invoices"
          }
        >
          <i
            style={{ height: Math.max(5, (80 * w.hits) / max) + "%" }}
            className={w.hits ? "hit" : ""}
          >
            {large && <small>{w.hits}</small>}
          </i>
        </div>
      ))}
    </div>
  );
}
function RuleName({ rule: r }: { rule: Rule }) {
  const Icon = (
    {
      duplicate: Copy,
      amount: ReceiptText,
      po: FileCheck2,
      bank: Landmark,
      tax: Calculator,
      currency: Coins,
    } as Record<string, typeof Copy>
  )[r.signal];
  return (
    <span className="name">
      <span className={"icon " + r.signal}>
        <Icon />
      </span>
      <span>
        <strong>{r.title}</strong>
        <small>{r.vendor}</small>
      </span>
    </span>
  );
}
function Modal({
  children,
  close,
  small = false,
}: {
  children: ReactNode;
  close: () => void;
  small?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current!;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      className={small ? "small" : ""}
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="inside">
        <button aria-label="Close" onClick={close} className="close">
          <X />
        </button>
        {children}
      </div>
    </dialog>
  );
}
function Summary({ rules }: { rules: Rule[] }) {
  const candidates = rules.filter((r) => r.status === "Candidate");
  return (
    <section className="summary">
      <div>
        <label>
          <Layers />
          Rules monitored
        </label>
        <strong>{rules.length}</strong>
      </div>
      <div>
        <label>
          <ShieldCheck />
          Retirement candidates
        </label>
        <strong>{candidates.length}</strong>
      </div>
      <div>
        <label>
          <Clock3 />
          Recoverable time
        </label>
        <strong>
          {hours(candidates.reduce((t, r) => t + r.weekly_minutes, 0))}{" "}
          <em>hrs/week</em>
        </strong>
      </div>
    </section>
  );
}
function List({ rules, open }: { rules: Rule[]; open: (key: string) => void }) {
  const [tab, setTab] = useState("All rules"),
    [query, setQuery] = useState(""),
    [filter, setFilter] = useState(false),
    [owner, setOwner] = useState(""),
    [source, setSource] = useState(""),
    [order, setOrder] = useState("");
  const shown = rules.filter(
    (r) =>
      (tab === tabs[0] || tab === r.status) &&
      (!owner || r.owner === owner) &&
      (!source || r.source === source) &&
      [r.id, r.vendor, r.title, r.owner, r.reason]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase().trim()),
  );
  if (order)
    shown.sort(
      (a, b) =>
        (order === "desc" ? -1 : 1) * (a.weekly_minutes - b.weekly_minutes),
    );
  function reset() {
    setQuery("");
    setTab(tabs[0]);
    setOwner("");
    setSource("");
    setOrder("");
  }
  return (
    <>
      <Summary rules={rules} />
      <div className="tools">
        <div className="tabs">
          {tabs.map((s, i) => {
            const n = rules.filter((r) => !i || s === r.status).length;
            return n || tab === s ? (
              <button
                key={s}
                className={s === tab ? "active" : ""}
                onClick={() => setTab(s)}
              >
                {i === 1 ? "Candidates" : s}
                <small>{n}</small>
              </button>
            ) : null;
          })}
        </div>
        <div className="searches">
          <label className="search">
            <Search />
            <input
              value={query}
              type="search"
              placeholder="Search rules..."
              aria-label="Search rules"
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <button
            className={owner || source ? "active" : ""}
            onClick={() => setFilter(!filter)}
            aria-expanded={filter}
          >
            <SlidersHorizontal />
            Filters{(owner || source) && " •"}
          </button>
        </div>
      </div>
      {filter && (
        <div className="filters">
          <ListFilter />
          <select
            aria-label="Owner"
            value={owner}
            onChange={(e) => setOwner(e.target.value)}
          >
            <option value="">All owners</option>
            {[...new Set(rules.map((r) => r.owner))].map((o) => (
              <option key={o}>{o}</option>
            ))}
          </select>
          <select
            aria-label="Source"
            value={source}
            onChange={(e) => setSource(e.target.value)}
          >
            <option value="">All sources</option>
            {Object.keys(sources).map((o) => (
              <option key={o}>{o}</option>
            ))}
          </select>
          <button onClick={reset}>Reset</button>
        </div>
      )}
      <div className="table">
        <table>
          <thead>
            <tr>
              <th>Rule</th>
              <th>Status</th>
              <th title="Weekly upstream hits, 4 weeks before and 8 after the change">
                Reason activity
              </th>
              <th>
                <button
                  onClick={() =>
                    setOrder(
                      order === "desc" ? "asc" : order === "asc" ? "" : "desc",
                    )
                  }
                >
                  Time / week <ArrowUpDown />
                  {order === "asc" ? "↑" : order ? "↓" : ""}
                </button>
              </th>
              <th>Owner</th>
              <th>Source</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => {
              const Source = sources[r.source];
              return (
                <tr key={r.id} onClick={() => open(r.id)}>
                  <td>
                    <button className="plain">
                      <RuleName rule={r} />
                    </button>
                  </td>
                  <td>
                    <Status value={r.status} />
                  </td>
                  <td>
                    <Chart rule={r} />
                  </td>
                  <td className="num">{hours(r.weekly_minutes)} hrs</td>
                  <td>
                    <Person name={r.owner} />
                  </td>
                  <td>
                    <span className="source">
                      <Source />
                      {r.source}
                    </span>
                  </td>
                  <td>
                    <ChevronRight />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {!shown.length && (
          <p className="empty">
            No matching rules. <button onClick={reset}>Clear filters</button>
          </p>
        )}
      </div>
      <footer>
        Showing {shown.length} of {rules.length} rules · Weekly time estimates
        exclude reviews required by other controls.
      </footer>
    </>
  );
}
function Evidence({
  r,
  accounts,
  run,
  shadow,
}: {
  r: Rule;
  accounts: Record<string, string>;
  run: (action: string, actor?: string, code?: string) => Promise<void>;
  shadow: () => void;
}) {
  const [approve, setApprove] = useState(false),
    [code, setCode] = useState(""),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState("");
  useEffect(() => {
    setApprove(false);
    setCode("");
  }, [r.version, r.snapshot]);
  const retired = r.status === "Retired";
  async function act(action: string) {
    setBusy(true);
    setErr("");
    try {
      await run(action, r.owner, code);
      setApprove(false);
      setCode("");
    } catch (e) {
      setErr(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="kicker">{r.id} &nbsp; / &nbsp; Invoice approval</div>
      <h2>{r.title}</h2>
      <div className="inline">
        <Status value={r.status} />
        <strong>{r.vendor}</strong>
      </div>
      <p>
        {retired
          ? "Manual review is off in this sandbox. Other mandatory controls still apply."
          : r.why}
      </p>
      <h3>Why this rule exists</h3>
      <p>
        Manually review all {r.vendor} invoices for {r.reason}.
      </p>
      <code>{r.predicate}</code>
      <details>
        <summary>
          {r.source} · {r.ref}
        </summary>
        <blockquote>{r.excerpt}</blockquote>
      </details>
      <h3>Upstream evidence</h3>
      <div className="box">
        <strong>{r.change}</strong>
        <p>{r.change_date} · Incoming matches before manual review</p>
        <Chart rule={r} large />
        <div className="split">
          <small>4 weeks before · {r.historic} hits</small>
          <small>
            8 weeks after · {r.hits} / {r.received} hits
          </small>
        </div>
      </div>
      <div className="facts">
        <span>Received with issue → paid with issue</span>
        <strong>
          {r.hits} → {r.paid_hits}
        </strong>
        <span>Intake ledger</span>
        <strong>{r.complete ? "Reconciled" : "Missing data"}</strong>
        <span>Unknown outcomes</span>
        <strong>{r.unknown}</strong>
        <span>95% upper bound on incoming risk</span>
        <strong>{bound(r)}</strong>
        <span>95% upper bound on unsafe releases</span>
        <strong>
          {r.release_upper === null
            ? "—"
            : (100 * r.release_upper).toFixed(3) + "%"}
        </strong>
      </div>
      {r.day_upper !== null && (
        <p className="note">
          These bounds assume independent invoices. If errors cluster by day,
          the 56 observed days give a {(r.day_upper * 100).toFixed(2)}% upper
          bound on days with errors. That exceeds the 1% threshold.
        </p>
      )}
      <h3>Shadow replay</h3>
      <div className="box">
        <b>
          {r.changed} decisions change · {r.unsafe} unsafe approvals
        </b>
        <p>
          {r.changed} reviews × {r.minutes} min ÷ 8 weeks ={" "}
          {hours(r.weekly_minutes)} hours per week
        </p>
        <button onClick={shadow}>
          Inspect invoices <ArrowRight />
        </button>
      </div>
      <h3>Owner &amp; controls</h3>
      <Person name={r.owner} />
      {approve && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            act("retire");
          }}
          className="box approval"
        >
          <b>Retire for {r.vendor}?</b>
          <p>
            Approve as {r.owner} with demo PIN {accounts[r.owner]}. This only
            changes the sandbox policy.
          </p>
          <input
            autoFocus
            required
            placeholder="Demo PIN"
            aria-label="Demo PIN"
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
          <button className="primary" disabled={busy}>
            Confirm retirement
          </button>
          <button type="button" onClick={() => setApprove(false)}>
            Cancel
          </button>
        </form>
      )}
      {!approve && (
        <div className="actions">
          {retired ? (
            <button
              disabled={busy}
              className="primary"
              onClick={() => act("rollback")}
            >
              <Undo2 />
              Roll back
            </button>
          ) : (
            <button
              disabled={busy || r.status !== "Candidate"}
              className="primary"
              onClick={() => setApprove(true)}
            >
              <LockKeyhole />
              Approve retirement
            </button>
          )}
          <button
            disabled={busy}
            onClick={() => act(r.injected ? "clear" : "inject")}
          >
            <FlaskConical />
            {r.injected ? "Clear test event" : "Inject failure"}
          </button>
        </div>
      )}
      {err && <p role="alert">{err}</p>}
      <p className="note">
        Injecting a matching invoice rechecks the policy and automatically
        restores retired rules. Clearing the event never reapproves retirement.
      </p>
    </>
  );
}
function Replay({
  rules,
  id,
  select,
  open,
}: {
  rules: Rule[];
  id: string;
  select: (s: string) => void;
  open: (s: string) => void;
}) {
  const [rows, setRows] = useState<Trace[]>([]),
    [mode, setMode] = useState("All"),
    [limit, setLimit] = useState(30),
    [err, setErr] = useState(""),
    [trace, setTrace] = useState<Trace | null>(null);
  const r = rules.find((x) => x.id === id)!;
  useEffect(() => {
    let live = true;
    setRows([]);
    setErr("");
    setMode("All");
    setLimit(30);
    api<{ report: Rule; traces: Trace[] }>("rules/" + id + "/shadow")
      .then((data) => {
        if (!live) return;
        if (data.report.version !== r.version)
          throw Error("Policy changed. Reload the inventory.");
        setRows(
          data.traces.sort(
            (a, b) =>
              Number(b.unsafe) - Number(a.unsafe) ||
              Number(b.match) - Number(a.match),
          ),
        );
      })
      .catch((e) => live && setErr(String(e)));
    return () => {
      live = false;
    };
  }, [id, r.version]);
  const filtered = rows.filter(
    (t) =>
      mode === "All" ||
      (mode === "Changed"
        ? t.before !== t.after
        : mode === "Unsafe"
          ? t.unsafe
          : !t.finding),
  );
  return (
    <>
      <div className="inline">
        <select
          aria-label="Replay rule"
          value={id}
          onChange={(e) => select(e.target.value)}
        >
          {rules.map((x) => (
            <option key={x.id} value={x.id}>
              {x.id} · {x.vendor} — {x.title}
            </option>
          ))}
        </select>
        <button onClick={() => open(id)}>
          View evidence <ChevronRight />
        </button>
      </div>
      <p>
        Replay of the same {r.received} incoming invoices with one rule switched
        off. Mandatory reviews remain in force. No payments are sent.
      </p>
      <div className="facts box">
        <span>Current sandbox policy</span>
        <strong>{r.status === "Retired" ? "Rule off" : "Rule on"}</strong>
        <span>Paid invoices with matching issue</span>
        <strong>{r.paid_hits}</strong>
        <span>Upstream hits after change</span>
        <strong>{r.hits}</strong>
        <span>Reviews → approvals</span>
        <strong>{r.changed}</strong>
        <span>Unsafe approvals</span>
        <strong>{r.unsafe}</strong>
      </div>
      <div className="tools">
        <div className="tabs">
          {["All", "Changed", "Unsafe", "Unknown"].map((x) => (
            <button
              key={x}
              className={mode === x ? "active" : ""}
              onClick={() => setMode(x)}
            >
              {x}
            </button>
          ))}
        </div>
        <button
          disabled={!rows.length}
          onClick={() => download(id + "-traces", { r, rows })}
        >
          <Download />
          Export traces
        </button>
      </div>
      {err ? (
        <p role="alert">{err}</p>
      ) : (
        <div className="table">
          <table>
            <thead>
              <tr>
                {[
                  "Invoice",
                  "Date",
                  "Reason hit",
                  "With rule",
                  "Without rule",
                  "Finding",
                  "",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, limit).map((t) => (
                <tr key={t.id} onClick={() => setTrace(t)}>
                  <td>
                    <button className="plain">{t.id}</button>
                  </td>
                  <td>{t.day}</td>
                  <td>{t.match ? "Yes" : "No"}</td>
                  <td>{t.before}</td>
                  <td>{t.after}</td>
                  <td className={t.unsafe ? "danger" : ""}>
                    {t.finding || "Unknown"}
                  </td>
                  <td>
                    <ChevronRight />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!filtered.length && (
            <p className="empty">
              {rows.length ? "No matching invoices" : "Replaying…"}
            </p>
          )}
        </div>
      )}
      {filtered.length > limit && (
        <p>
          <button onClick={() => setLimit(limit + 50)}>
            Show more ({filtered.length - limit} remaining)
          </button>
        </p>
      )}
      {trace && (
        <Modal small close={() => setTrace(null)}>
          <h2>{trace.id}</h2>
          <p>Current sandbox decision · {trace.current}</p>
          <code>{r.predicate}</code>
          <pre>{JSON.stringify(trace, null, 2)}</pre>
        </Modal>
      )}
    </>
  );
}
function App() {
  const [data, setData] = useState<Inventory>(),
    [page, setPage] = useState(3),
    [detail, setDetail] = useState(""),
    [replay, setReplay] = useState("AP-001"),
    [help, setHelp] = useState(false),
    [err, setErr] = useState(""),
    [notice, setNotice] = useState("");
  async function reload() {
    const d = await api<Inventory>("inventory");
    setData(d);
    setErr("");
  }
  useEffect(() => {
    if (page !== 3) reload().catch((e) => setErr(String(e)));
  }, [page]);
  useEffect(() => {
    if (notice) {
      const timer = setTimeout(() => setNotice(""), 3600);
      return () => clearTimeout(timer);
    }
  }, [notice]);
  function go(i: number) {
    setPage(i);
    setDetail("");
    window.scrollTo(0, 0);
  }
  const selected = data?.rules.find((x) => x.id === detail);
  async function run(action: string, actor?: string, code?: string) {
    if (!selected) return;
    try {
      await api("rules/" + detail + "/actions", {
        action,
        actor,
        code,
        version: selected.version,
        snapshot: selected.snapshot,
      });
      await reload();
      setNotice(
        action === "retire"
          ? "Rule retired in sandbox"
          : action === "rollback"
            ? "Rule restored"
            : action === "clear"
              ? "Test event removed"
              : selected.status === "Retired"
                ? "Upstream hit · rule automatically restored"
                : "Upstream failure recorded",
      );
    } catch (e) {
      await reload();
      throw e;
    }
  }
  const actions: Record<string, string> = {
    retire: "Retired",
    rollback: "Rolled back",
    inject: "Failure injected",
    clear: "Test event cleared",
    "auto-restore": "Auto-restored after upstream hit",
  };
  return (
    <>
      <header>
        <div className="wrap bar">
          <div className="brand">
            <img src="/mark.svg" alt="" />
            Chesterton
          </div>
          <nav>
            {[3, 0, 1, 2].map((i) => {
              const name = pages[i];
              const Icon = [BookOpen, FlaskConical, History, Layers][i];
              return (
                <button
                  key={name}
                  className={page === i ? "active" : ""}
                  onClick={() => go(i)}
                >
                  <Icon />
                  {name}
                </button>
              );
            })}
          </nav>
          <div className="right">
            <span className="demo">
              <i />
              {page === 3 ? "Upstream study" : "Synthetic data"}
            </span>
            <button
              aria-label="How it works"
              title="How it works"
              onClick={() => setHelp(true)}
            >
              <CircleHelp />
            </button>
          </div>
        </div>
      </header>
      <main className="wrap">
        {page === 3 ? (
          <Study />
        ) : (
          <>
            <div className="heading">
              <div>
                <div className="kicker">
                  <BookOpen />
                  Invoice approval
                </div>
                <h1>{pages[page]}</h1>
              </div>
              {data && page === 0 && (
                <div className="inline">
                  <button
                    onClick={() =>
                      download("chesterton-evidence", {
                        rules: data.rules,
                        events: data.events,
                      })
                    }
                  >
                    <Download />
                    Export
                  </button>
                  <button
                    className="primary"
                    onClick={() => {
                      setReplay(
                        data.rules.find((r) => r.status === "Candidate")?.id ||
                          "AP-001",
                      );
                      go(1);
                    }}
                  >
                    <Play />
                    Run shadow replay
                  </button>
                </div>
              )}
              {data && page === 2 && (
                <button
                  onClick={() => download("chesterton-audit", data.events)}
                >
                  <Download />
                  Export log
                </button>
              )}
            </div>
            {err && (
              <p role="alert">
                {err} <button onClick={() => location.reload()}>Retry</button>
              </p>
            )}
            {!err && !data && <p>Checking upstream evidence…</p>}
            {data && page === 0 && <List rules={data.rules} open={setDetail} />}
            {data && page === 1 && (
              <Replay
                rules={data.rules}
                id={replay}
                select={setReplay}
                open={setDetail}
              />
            )}
            {data && page === 2 && (
              <section>
                {!data.events.length ? (
                  <div className="empty box">
                    <History />
                    <h3>No policy changes yet</h3>
                    <p>
                      Retire a candidate or inject a test event to begin the
                      log.
                    </p>
                    <button onClick={() => go(0)}>Browse rules</button>
                  </div>
                ) : (
                  data.events.map((e) => (
                    <details className="box log" key={e.rule + e.version}>
                      <summary>
                        {e.rule} · {actions[e.action]} · {e.actor}{" "}
                        <small>{new Date(e.at).toLocaleString()}</small>
                      </summary>
                      <p>
                        {e.evidence.hits} upstream hits · {e.evidence.unsafe}{" "}
                        unsafe approvals · Version {e.version}
                      </p>
                      <code>{e.snapshot}</code>
                      <button onClick={() => setDetail(e.rule)}>
                        Current evidence
                      </button>
                    </details>
                  ))
                )}
              </section>
            )}
          </>
        )}
      </main>
      {selected && data && (
        <Modal
          close={() => {
            setDetail("");
            setNotice("");
          }}
        >
          <Evidence
            r={selected}
            accounts={data.demo_accounts}
            run={run}
            shadow={() => {
              setReplay(selected.id);
              go(1);
            }}
          />
          {notice && <aside role="status">{notice}</aside>}
        </Modal>
      )}
      {help && (
        <Modal small close={() => setHelp(false)}>
          <h2>How Chesterton works</h2>
          {page === 3 ? (
            <>
              <p>
                These five rules come from Django’s SQLite backend. Each is
                linked to a source revision, ticket and pull request.
              </p>
              <h3>What did removal change?</h3>
              <p>
                Each replay forced one version check to its modern value, then
                reran the same Django test labels on each SQLite engine. Select
                “3.47.2 only” to see how testing one recent engine could hide a
                regression.
              </p>
              <p>
                Keep means a supported engine failed. Retired means Django
                already removed the check. The study is read-only and shows
                recorded test runs.
              </p>
            </>
          ) : (
            <>
              <p>
                This sandbox contains 20 synthetic invoice rules. Open a row for
                its source, owner and evidence.
              </p>
              <h3>Read the activity bars</h3>
              <p>
                Each bar counts incoming matches in one week. The divider marks
                the vendor change on October 1, 2026. Four weeks precede the
                change and eight follow it. Reviews cannot hide incoming
                problems.
              </p>
              <h3>Review the gates</h3>
              <p>
                Any new hit means Keep. A different issue exposed by replay
                means Blocked. Missing evidence or insufficient volume is
                Inconclusive.
              </p>
              <p>
                Candidates need prior hits, complete data, no unsafe approvals
                and a one-sided 95% upper bound below 1%, assuming independent
                invoices. These model estimates cannot guarantee safety.
              </p>
              <p>
                Time estimates use simulated handling minutes. Demo identities
                and PINs are public. No real workflows are connected.
              </p>
            </>
          )}
        </Modal>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
