# Experiment_1 Documentation

## Enviornment
- **System OS**: Microsoft Windows 11 Education

- **CPU**: Processor	13th Gen Intel(R) Core(TM) i7-13620H, 2400 Mhz, 10 Core(s), 16 Logical Processor(s)

- **Memory**: 16 GB DDR5 5200 MT/s

## Tools warm-up
**Question ✍️:** How many events per second can sklearn-single (batch 1) and treelite (1T) (batch 64) process on your machine?

**Answer**: sklearn-single (batch 1) has a throughput of 7.1 eps (Events Per Second), while treelite(1T) (batch 64) has a throughput of 5,900.5 eps

---

**Question ✍️:** What are the RPS and the 95th percentile with 5 users and with 40 users?

**Answer**: RPS is roughly ~200, 95th percentile is ~55 ms

---

**Question ✍️:** What was the highest utilization (tile 5) during the warm-up?

**Answer**: Highest Utilization Reached 18.13%

---

**Question ✍️:** Pick one alert: which host, user, MITRE technique and anomaly score does it have?

**Answer**: Picking alert that occured on Dec 17 4:43:39 PM; `SpanId` **a9fe0748eed28cd7** ; `TraceId:` **e436cc11b584b758223df3ea8b7d49c1** ;

Host: `win-06`

User: `user_058`

MITRE technique: `T1110:BruteForce`

Anomaly Score: `0.08769`

---

**Question ✍️:** How long was the event in the queue, and how long did the worker process the batch?

**Answer**: Trace chosen is **e436cc11b584b758223df3ea8b7d49c1**![Warmup Trace e436cc11b584b758223df3ea8b7d49c1](Report_assets/Warmup_trace.png)
The event was in queue for ~4ms. The worker took 4.3868ms to process the batch.

---

**Question ✍️:** Is the SLA status of `warmup` PASS or FAIL? Which number decides it?

**Answer**: The SLA status of `warmup` is PASS. The numbers that decide it are **SLA Limit: Max p95 E2E Latency (ms) < 1000** and **SLA Limit: Max Consumer Lag (events) < 500**. Ours falls well within limits.

---

## Reference experiments

### Baseline Run


## Experiment
 **Question:**

**Hypothesis (with a reason):**

**Load (exact Locust command or code change):**

**Before (exact worker command, run_ids, EPS / lag / p95 / utilization):**

**Change:**

**After (run_ids and the same metrics):**

**Conclusion: confirmed or rejected, and why:**




### Load test experiment configuration:

- Number of Users: 40
- Ramp Up: 5
- Host: http://127.0.0.1:8082
- Run Time: X
- Product Batch: 1
- Run Id: `experiment`
- Target Topic: secops.raw.1p
- Trace Sample Rate: 0.1