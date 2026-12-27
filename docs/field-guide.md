# Chesterton | Field guide

## Résumé

**Chesterton — Compatibility analysis and policy replay**

- Traced five Django compatibility checks through six upstream commits and ran 12 paired removal experiments across three SQLite builds. Reproduced regressions in all three current checks that testing only the newest engine would have missed.
- Automated upstream evidence reproduction in GitHub Actions and built a React interface for inspecting source, skipped tests and failure details.

**Optional invoice sandbox bullets**

Python, FastAPI, SQLite, React, TypeScript, Docker, Playwright

- Built a policy review system that extracts rules from four source formats and replays decisions against raw invoice intake. On 15,171 synthetic post-change invoices, identified five retirement candidates worth an estimated 38 review hours per week.
- Implemented versioned owner approvals, atomic audit logging, one-click rollback and automatic restoration on simulated regressions. Stress-tested correlated failures across 200 runs, exposing 20 false nominations under an invoice-independence assumption.

Keep the synthetic qualifier. Avoid presenting the time estimate as money saved or customer impact.

## Interview opening

> I started with a question about deleting rules. What would persuade me that a workaround had become unnecessary? I forced Django to take the modern path and all 164 executed aggregation tests passed on SQLite 3.47.2. That engine already took the modern path. On a supported older engine the same change broke a real query. For two other checks, maintainers had dropped the affected versions, so I could explain why those removals made sense.

The Django changes belong to their upstream authors. Chesterton contributes analysis and reproduction. The historical outcomes were known before evaluation. There is no claim of an upstream contribution or discovery of a previously unknown bug.

## Invoice demo opening

> A supplier sent 26 duplicate invoices and finance paid zero of them. Should we stop reviewing that supplier? The payment system alone cannot tell us. Chesterton examines the invoices before the control runs, then replays each decision with that control disabled. In this example, the rule prevented 25 additional bad approvals. Another supplier looked clean on the original check, but reviewers were also catching invalid delivery receipts. We kept both rules.

## What a pilot needs

**Meet accounts payable and the platform owner.** Identify which controls are discretionary. Exclude legal obligations, contractual requirements and fraud controls that cannot be retired through this process. Find out whether the vendor changes its own behavior when it knows a review is in force.

**Locate the boundary.** Capture original messages before normalization, deduplication and manual triage. Preserve arrival time, sender and immutable event ID. Confirm that the supposedly raw stream has no upstream filter that already removes the issue. Reconcile to a separately maintained ledger and sample rejected invoices. Equal daily counts alone cannot detect offsetting missing and extra records.

**Define the reason with the reviewer.** Verify source, owner and check against known historical failures. Determine whether the relevant unit is a submission, a batch or an ERP release. Review loss severity, seasonality and delayed outcomes. Repeated attempts and correlated submissions weaken the invoice model. Day-level observations may also be correlated. Pre-register the evaluation window, threshold and stopping rule. The demo's 1% target is illustrative.

**Verify the counterfactual.** Run the historical production policy and the proposed policy on identical inputs. First confirm that baseline replay reproduces logged decisions. Investigate differences and retain all higher-priority controls. Keep the replay worker isolated from writes, notifications and payment credentials. Obtain independent labels for changed decisions, including delayed disputes. A no-op replay cannot establish what suppliers would do after retirement.

**Ship a limited rollout.** Replace demo PINs with SSO and enforce resource-level authorization on the server. Bind approvals to policy versions, evidence hashes and expiration times. Require a second reviewer for higher exposures. Store the signed decision record separately with retention controls. Start with a small traffic slice under secondary review and a tested fail-closed restore path. Monitor source freshness, new upstream matches, adverse outcomes and policy drift. Measure net reviewer minutes after escalations and rework.

## Engineering boundaries

- Historical replay changes exactly one vendor-wide rule at a time. New rules sharing scope would require joint replay and interaction tests before combining savings estimates.
- The first four weeks establish a positive control. They cannot prove the detector still sees the same fields after migration. Compare schema versions and replay known failed examples through the new ingestion path.
- The two zero-event bounds describe individual probabilities under fixed independent trials. They do not cover correlated batches, multiple decisions, changing risk, or an unknown harm that adjudicators never labeled. With only 56 days, the upper bound for zero failed days is about 5.21%.
- The synthetic generator and benchmark labels are deliberately aligned to test behavior. Use an independent holdout and blind adjudication before making any claim about deployment accuracy.
- The audit log shares SQLite with policy state. It supports local inspection and optimistic concurrency. Administrators could modify it. No remote policy or payment is changed by this project.
