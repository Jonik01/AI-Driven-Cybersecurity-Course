# Lab 2a - Morpheus Lite SOC Simulation

**Date:** 2026-12-08  
**Alert:** `alert-0-51`  
**Correlation ID:** `151bcd2c-c77d-4c1b-8017-ad6c968a1bf5`

## Run and selected case

The lab environment and dashboard were available. The documented test suite passed (**5 passed**). At case review, the dashboard showed 33 cases, 4 high-risk cases, 4 pending human reviews, and 0 Meta-AI escalations. The same alert ID appeared in the selected case, queue, and case details.

| Field | Finding |
|---|---|
| Risk score | 100 |
| User / host | `svc-backup` / `web-01` |
| Event type | `suspicious_process` |
| Fingerprint | User-specific; 200 profile samples; maximum z-score 320.9823 |
| XAI provider | `deterministic` (rule-based fallback; see analysis) |
| RAI approval required | Yes |
| Human decision | `approve` |

## Evidence and pipeline trace

The matching raw event is at `raw.logs` partition 0, offset 51 (event ID `86a0ab27-8368-4468-b52e-250da34b08cc`). It records **14 failed logins**, **44,236,995 bytes outbound** (~44.2 MB), **294 processes**, source IP `185.220.101.5`, country code `KP`, and label `suspicious`.

| Kafka topic | Alert-related finding |
|---|---|
| `raw.logs` | Offset 51 contains the source event and matching correlation ID. |
| `morpheus.alerts` | Offset 14: risk score 100; Isolation Forest plus user-fingerprint detector. |
| `agent.investigations` | Offset 14: threat hunter flags possible post-compromise activity, brute force/credential stuffing, data exfiltration, and significant behavior deviation. |
| `agent.explanations` | Offset 14: seven evidence points; deterministic rule-based explanation. |
| `audit.rai` | Offset 14 at the corresponding pipeline time: isolation may be recommended, but human approval is required; evidence count 7. The record itself has no alert ID, so it was matched by its pipeline position/time and recommendation. |
| `agent.meta_ai` | Offset 14: approved, no issues or questions, uncertainty 0; reflection says the decision is sufficiently supported. |
| `human.decisions` | Offset 0: `approve` recorded for this alert and correlation ID; dashboard review count decreased after submission. |

`alert_id` keeps the case synchronized in the dashboard. `correlation_id` connects its records across backend stages where the alert ID may not be included.

> **Screenshot 1 - Dashboard after human review:** The selected `alert-0-51` row shows risk score 100, host `web-01`, and `human_decision=approve`; the pending-review count is 3.
>
> ![Dashboard showing alert-0-51 and its approved human decision](Screenshots/Dashboard.png)

> **Screenshot 2 - Redpanda raw event:** The matching `raw.logs` record at offset 51 shows host `web-01`, source IP `185.220.101.5`, event type `suspicious_process`, 14 failed logins, 44,236,995 outbound bytes, 294 processes, and country code `KP`.
>
> ![Redpanda raw event for alert-0-51](Screenshots/Screenshot_RawLog_alert-0-51.png)

> **Screenshot 3 - Human decision record:** The `human.decisions` topic shows the offset-0 record for `alert-0-51`, with decision `approve` and its correlation ID.
>
> ![Redpanda human decision record for alert-0-51](Screenshots/HumanDecision.png)

## Analysis and human decision

**Detection.** The strongest evidence is the combination of failed logins, substantial outbound volume, high process count, `suspicious_process`, an out-of-profile country, and an extreme user-fingerprint deviation. Isolation Forest predicted an anomaly (`-1`; score `-0.0744`). The fingerprint's largest deviations were `bytes_out` z=320.9823 and `login_hour` z=141.3506. These are synthetic telemetry values and model outputs, not independent proof of compromise.

**XAI.** Its explanation matches the displayed evidence. However, the explanation record shows `provider=deterministic`, `model=rule-based-explainer`, `confidence=1`, and `fallback_used=true`: the local generation service at `localhost:11434` was unavailable. Therefore the confidence value should not be treated as calibrated certainty or as an independent investigation.

**RAI.** The policy allowed the recommendation but explicitly required human approval before isolation. The policy note and seven evidence points constrain the response: the AI did not have authority to isolate the host by itself.

**Meta-AI.** It approved the recommendation and reported no issues, questions, or uncertainty. It did not challenge the missing process lineage or outbound destination, so its review was confirmatory rather than meaningfully critical.

**Human decision.** I approved the RAI-recommended temporary isolation of `web-01`. Given the aligned indicators, temporary containment was proportionate to reduce the risk of continued activity. The event lacks process lineage and destination details, so these should be checked and the decision reassessed if the evidence is not substantiated.

**Reflection.** The raw telemetry most influenced the decision. It agreed with the AI recommendation, but on the underlying event indicators rather than Meta-AI's approval alone. RAI meaningfully preserved human authority. More process, destination, and endpoint/network context could change the decision. Human authority should be strongest before high-impact response actions. Automatically isolating a host risks disrupting legitimate backup or business activity if an alert is false or misinterpreted.

## Export

The provided exporter created `exports\morpheus_lite_20261208_191635.parquet` at **2026-12-08 19:16:35 UTC** with **743 rows**. The `human.decisions` Kafka record is present, but this Parquet file does **not** contain it: its schema has only `alert`, `investigation`, `rai`, `xai`, `meta_ai`, and `status`.

**Why the decision is missing from Parquet:** the audit JSONL contains different record shapes: case records have the six fields above, while a decision is stored under `human_decision`. `AuditStore.export_parquet` passes these mixed dictionaries to `pyarrow.Table.from_pylist` without an explicit schema. PyArrow infers the columns from the case records and drops the later-only `human_decision` field. The command succeeds and reports 743 records, but the decision is not serialized. The exporter is provided and was intentionally left unchanged.

As a separate alternative, `export_research_data_fixed.py` combines schemas across record shapes and wrote `exports\morpheus_lite_fixed_20261208_194943_815784.parquet` at **2026-12-08 19:49:43 UTC**. Validation confirmed **743 rows** and one `human_decision` record for `alert-0-51` with decision `approve`. The provided exporter remains unchanged.
