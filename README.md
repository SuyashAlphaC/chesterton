# Chesterton

[![Django evidence](https://github.com/SuyashAlphaC/chesterton/actions/workflows/upstream.yml/badge.svg)](https://github.com/SuyashAlphaC/chesterton/actions/workflows/upstream.yml) [![Verify Chesterton](https://github.com/SuyashAlphaC/chesterton/actions/workflows/check.yml/badge.svg)](https://github.com/SuyashAlphaC/chesterton/actions/workflows/check.yml)

**When can a team safely remove a workaround?** Chesterton connects a rule to the problem it was meant to prevent, then tests what changes if the rule disappears.

## Real case study · Django and SQLite

Removing a Django workaround passed 164 aggregation tests on SQLite 3.47.2, with six skipped. On SQLite 3.37.2, the same edit broke [a supported query](https://code.djangoproject.com/ticket/34967). That newer engine never needed the workaround, so the green run told us very little.

The default inventory traces **five real compatibility checks** through Django commits, tickets and pull requests. We ran **12 paired experiments** using three compiled SQLite versions. All three checks still present at the pinned revision had counterexamples. Django’s maintainers had already removed the other two after raising the minimum SQLite version. This study reproduces the rationale behind that decision.

![Django rule inventory with a regression hidden by a newer SQLite engine](docs/django.png)

Select **3.47.2 only** to hide the older engine. Clear it, inspect the failure, then open **Native column removal** to see how a support change can make a real failure irrelevant. The study is read-only and ships with recorded upstream test results.

[Reproduction guide](research/README.md) · [Test results](web/src/evidence/replay.json) · [Source changes](web/src/evidence/history.json) · [Interview notes](docs/field-guide.md)

## Run locally

Use Docker with Compose v2.

```sh
docker compose up --build -d --wait
```

Open [Chesterton](http://localhost:8741) or the [API reference](http://localhost:8741/docs). Run `docker compose down` to stop it. The named volume preserves the SQLite database. Each browser profile gets a sandbox UUID stored in local storage. Use a fresh private window for a clean inventory.

Alternatively use Python 3.12, uv and Node 24.

```sh
uv sync --frozen --python 3.12
(cd web && npm ci && npm run build)
uv run uvicorn app.main:app --port 8741
```

## Invoice sandbox · synthetic workflow

**Which invoice approval rules can a finance team safely stop enforcing?**

Harbor Steel sent 26 duplicate invoices in eight weeks. None reached payment. A dashboard measuring only completed payments would suggest retiring manual review. Replaying the incoming invoices shows that disabling the rule would release 25 duplicates. Another control catches the last one.

Chesterton links a rule to a testable reason, measures it upstream, and compares decisions with the rule on and off. It nominates candidates for an owner to review. All companies, invoices, accounts and time estimates in this demo are synthetic.

![Rule inventory](docs/inventory.png)

### Demo in 90 seconds

1. Choose **Invoice sandbox** and open **Harbor Steel**. Compare 26 incoming hits with zero paid hits. Select **Inspect invoices → Unsafe** to see the 25 changed decisions.
2. In **Shadow replay**, choose **Vale Packaging** and filter **Unsafe**. The currency mismatch disappeared, yet two invalid delivery receipts would slip through. The rule stays.
3. Open **Northstar Supply** in **Invoice sandbox**. Inspect the original Python call, machine check, vendor change, and 22 pre-change hits. Review 802 incoming invoices after the change and 758 avoidable manual reviews. Consider whether submissions fail in batches.
4. Select **Approve retirement**, then use Maya Chen’s displayed demo PIN. Open the rule to roll back, or choose **Inject failure** to simulate a recurrence. The monitor restores review and writes the evidence to **Audit log**. Clearing the test event requires fresh approval to retire again.

[Replay walkthrough](docs/Chesterton.mp4) · [Interview notes](docs/field-guide.md) · [Reproducible benchmark](docs/benchmark.json)

### Invoice results and a failure case

The fixed seed includes 15,171 observed post-change invoices across 20 rules. Five rules qualify for review, nine still have upstream hits, four lack enough evidence and two are blocked by other findings. The five candidates account for **38.0 modeled hours/week**, rounded from the sum of reviews that actually change multiplied by handling minutes divided by eight weeks. No realized savings are claimed.

| Selection method | Eligible selected | Ineligible selected | Eligible missed |
| --- | ---: | ---: | ---: |
| Zero matching invoices paid | 5 | 15 | 0 |
| Zero matching invoices received | 5 | 6 | 0 |
| Upstream evidence plus shadow gates | 5 | 0 | 0 |

These are regression fixtures with planted labels. The 30-seed sweep changes traffic and defect placement while preserving the same classes. It exercises 451,940 observed post-change invoices and includes the demo seed. It cannot establish generalization to a customer.

**What breaks the model?** A separate simulation gives an entire day a 1/28 chance of failing. With 56 days of history, even an active defect may never appear. Treating individual invoices as independent incorrectly nominated the rule in 20 of 200 trials. Using days as the unit nominated zero because 56 independent days cannot satisfy a 1% threshold. That conservative approach also rules out genuinely clean vendors in this short window. The two modes estimate different event probabilities.

### How the invoice workflow works

- [Discovery](app/discovery.py) reads literal Python calls via AST, controlled ticket and chat templates, and repeated overrides from CSV. The [reviewed registry](fixtures/controls.json) binds each vendor and signal to a stable ID, owner, estimated handling minutes and change. Ambiguous or missing registered matches stop startup. Unrecognized text receives no automatic authority.
- [Evidence](app/evidence.py) evaluates six typed predicates on raw intake. Duplicate detection retains normalized invoice numbers across the migration boundary. Ledger totals cover every day in a four-week positive-control period and eight-week observation period. Each invoice has an adjudication, separate from its paid flag. Missing outcomes or ledger gaps prevent a nomination.
- **Replay** runs the same ordered events through two side-effect-free policies. Mandatory reviews survive either policy. A changed decision is unsafe if the upstream predicate matches or an adjudicator found any issue. A clean observation period requires prior hits and zero observed unsafe releases.
- **Uncertainty** uses the one-sided 95% exact binomial upper bound for zero events, `1 - 0.05^(1/n)`. Both incoming risk and unsafe-release risk must be below the illustrative 1% cutoff. Their denominators are all units and units with a changed decision, respectively. Each needs at least 299 independent units. These bounds are separate, without simultaneous coverage across rules or repeated looks.
- [Policy service](app/main.py) checks owner, demo PIN, eligibility, revision and snapshot digest inside a SQLite write transaction. The audit entry and policy change commit together. Restoring enforcement is available to the operator. A new injected match triggers restoration. A changed snapshot invalidates a prior retirement. Shadow traces expose the currently enforced sandbox decision.
- [Web app](web/src/main.tsx) uses React and TypeScript. It offers source inspection, filters, invoice-level counterfactuals, report and trace export, and a policy log. Fonts, illustration and assets ship locally.

## Test an offline extract

```sh
uv run python -m app.offline --example AP-001 > /tmp/northstar.json
uv run python -m app.offline --evaluate /tmp/northstar.json
```

Use the example as a schema. Replace the rows with a **redacted**, single-vendor, ordered extract for a registered control. Supply separate daily counts including missing deliveries, an ISO change date, a unique event ID, invoice number, comparison fields, mandatory control flag, payment outcome and an independent finding. Use `Clear` for adjudicated good invoices and JSON `null` for unknown outcomes. Use surrogate bank IDs. Omit `risk_unit` for conservative daily analysis. The example explicitly sets `invoice` to reproduce the UI. Offline analysis returns JSON without writing to the sandbox.

## Verify

```sh
uv run pytest -q
uv run ruff check app research tests
uv run python -m app.benchmark
uv run playwright install chromium
uv run python tests/browser.py
```

The browser test expects a running service. Set `CHROME_CHANNEL=chrome` to use installed Chrome, or `BASE_URL` to point to another local port. See the [CI workflow](.github/workflows/check.yml).

## Scope

This is a local Forward Deployed Engineering prototype. The sandbox assumes one reviewed vendor-wide rule per vendor, a fixed migration date, a preserved mandatory control and synthetic findings. It runs historical replay and explicit fault injection. It has no live feed, real SSO, agent access, payment integration or autonomous deletion. Demo PINs are intentionally public. Keep the service local and away from sensitive data. See the [field guide](docs/field-guide.md) for deployment requirements.
