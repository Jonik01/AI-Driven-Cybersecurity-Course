# Experiment Documentation
This is a guided run with instructions from [HIT-ai-cybersecurity-labs/Lab5 Accelerated AI](https://github.com/melofon/HIT-ai-cybersecurity-labs/tree/e4522c9283c5d98a0788617e262c864a72255e29/labs/lab5%20Accelerated%20AI). It goes through exploration of "high load" generated using `Locust` and performing multiple experiments and improvements. 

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
### **exp0_baseline**
Our baseline experiment with one event at a time using sklearn, led to overload and SLA FAILED
![Stage0 Burst Dashboard](<Report_assets/Stage 0 Dashboard.png>)
### **exp1_batch**
Model can now process 64 events as opposed to 1 per call, meaning lag disappears and SLA passes.
### **exp2_treelite**
Trees are now executed on a C++ engine, latency similar while utilization lower, meaning we get more processing capacity and SLA still passes. This engine will be used from now on in further experiments. 
### **exp3_one_worker**
Every worker got a 2ms wait for looking up threat in an external service, limiting possible throughput. Load got increased as well. both of these factors led to lag despite the fast inference, resulting in a FAILED SLA status.
### **exp4_scaled**
Worker count increased to 4, meaning work load is distributed, using the same limitations as before. This time the workers successfully deal with the high load and queue times dropped drastically. SLA passed.
### **exp5_dynbatch**
Each worker no longer loads the model, with features being shares to a shared server instead. after running the experiment we saw `total_requests`: 3015 `total_batches`: 2218, meaning requests from the workers were merged. 
![3 Service Waterfall](<Report_assets/3-service waterfall Stage 5.png>)
We can see that inference took longer because of the call and wait and lookup. The delay caused our `Max Consumer Lag` to reach 928, as well as `Max p95 E2E Latency` to reach 2445.9 Leading to a FAIL `sla_status`.
### **Table Overview**
| run_id          | sla_status | engine         | workers | peak_throughput_eps | max_consumer_lag | max_util_pct | p95_e2e_ms |
| --------------- | ---------- | -------------- | ------- | ------------------- | ---------------- | ------------ | ---------- |
| exp0_baseline   | FAIL       | sklearn-single | 1       | 35                  | 3351             | 99.6         | 131666.54  |
| exp1_batch      | PASS       | sklearn-batch  | 1       | 202.4               | 38               | 68.4         | 150.75     |
| exp2_treelite   | PASS       | treelite       | 1       | 203.5               | 35               | 3.2          | 49.02      |
| exp3_one_worker | FAIL       | treelite       | 1       | 422.9               | 17670            | 97.5         | 29321.94   |
| exp4_scaled     | PASS       | treelite       | 4       | 1018.2              | 136              | 65.9         | 148.34     |
| exp5_dynbatch   | FAIL       | remote         | 4       | 1013.3              | 928              | 88.1         | 2445.93    |

[Full Table](Exports/lab5_comparison.csv)



## Experiment
 **Question:** Can shortening Threat-Intelligence-Lookup time improve performance more than 4 workers horizontal scaling?

**Hypothesis (with a reason):** Using exp4 and exp3 as a baseline, We will decrease lookup incremantally by 0.5ms until there is none, looking to see improvement to the point of passing the results of exp4 with a single worker.

### *Baseline*
---

**Worker (from exp3):**
```bash
# First Run Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 2 --topic secops.raw.4p --workers 1 --run-id own_experiment_base1
# Second Run
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 2 --topic secops.raw.4p --workers 1 --run-id own_experiment_base2
```
**Load (From exp3):** 
```bash
# First Run
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment_base1 --autostart --autoquit 15
# Second Run
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment_base2 --autostart --autoquit 15
```


**Before (exact worker command, run_ids, EPS / lag / p95 / utilization):** 
| run_id               | sla_status | engine   | workers | peak_throughput_eps | max_consumer_lag | max_util_pct | p95_e2e_ms |
| -------------------- | ---------- | -------- | ------- | ------------------- | ---------------- | ------------ | ---------- |
| own_experiment_base1 | FAIL       | treelite | 1       | 424.8               | 17138            | 95.3         | 28031.02   |
| own_experiment_base2 | FAIL       | treelite | 1       | 394.2               | 18413            | 95.8         | 107072.37  |
| exp4_scaled          | PASS       | treelite | 4       | 1018.2              | 136              | 65.9         | 148.34     |


### Change
---
**Changed 2ms lookup to 1.5ms**

**First run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 1.5 --topic secops.raw.4p --workers 1 --run-id own_experiment1.5ms_1
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment1.5ms_1 --autostart --autoquit 15
```

**Second run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 1.5 --topic secops.raw.4p --workers 1 --run-id own_experiment1.5ms_2
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment1.5ms_2 --autostart --autoquit 15
```
**Reduced lookup to 1ms**
---

**First run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 1 --topic secops.raw.4p --workers 1 --run-id own_experiment1ms_1
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment1ms_1 --autostart --autoquit 15
```

**Second run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 1 --topic secops.raw.4p --workers 1 --run-id own_experiment1ms_2
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment1ms_2 --autostart --autoquit 15
```

**Reduced lookup to 0.5ms**
---

**First run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 0.5 --topic secops.raw.4p --workers 1 --run-id own_experiment0.5ms_1
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment0.5ms_1 --autostart --autoquit 15
```

**Second run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 0.5 --topic secops.raw.4p --workers 1 --run-id own_experiment0.5ms_2
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment0.5ms_2 --autostart --autoquit 15
```
**Reduced lookup to 0ms**
---

**First run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 0 --topic secops.raw.4p --workers 1 --run-id own_experiment0ms_1
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment0ms_1 --autostart --autoquit 15
```

**Second run**
```bash
# Worker
uv run lab5-worker --engine treelite --batch-size 16 --threads 1 --enrich-ms 0 --topic secops.raw.4p --workers 1 --run-id own_experiment0ms_2
# Locust
uv run locust -f src/lab5/locustfile.py --shape attack_surge --produce-batch 5 --target-topic secops.raw.4p --run-id own_experiment0ms_2 --autostart --autoquit 15
```

**After (run_ids and the same metrics):**
| run_id                | sla_status | engine   | workers | peak_throughput_eps | max_consumer_lag | max_util_pct | p95_e2e_ms |
| --------------------- | ---------- | -------- | ------- | ------------------- | ---------------- | ------------ | ---------- |
| own_experiment0.5ms_1 | PASS       | treelite | 1       | 1028.2              | 364              | 92.1         | 446.28     |
| own_experiment0.5ms_2 | PASS       | treelite | 1       | 1024.3              | 216              | 94.3         | 303.25     |
| own_experiment0ms_1   | PASS       | treelite | 1       | 1009.7              | 311              | 32.3         | 181.91     |
| own_experiment0ms_2   | PASS       | treelite | 1       | 1016.7              | 290              | 34.6         | 205.53     |
| own_experiment1.5ms_1 | FAIL       | treelite | 1       | 559.7               | 14056            | 95.6         | 54972.97   |
| own_experiment1.5ms_2 | FAIL       | treelite | 1       | 492.4               | 15410            | 92.2         | 33233.33   |
| own_experiment1ms_1   | FAIL       | treelite | 1       | 687.2               | 9766             | 95.2         | 21864.58   |
| own_experiment1ms_2   | FAIL       | treelite | 1       | 667.9               | 10150            | 93.2         | 19548.16   |
| own_experiment_base1  | FAIL       | treelite | 1       | 424.8               | 17138            | 95.3         | 28031.02   |
| own_experiment_base2  | FAIL       | treelite | 1       | 394.2               | 18413            | 95.8         | 107072.37  |
| exp4_scaled           | PASS       | treelite | 4       | 1018.2              | 136              | 65.9         | 148.34     |

### Conclusion
---
**Conclusion: confirmed or rejected, and why:** Our hypothesis appears to be proven correctly, as a gradual increase in performence is being observed which each overhead lookup reduction. However, The exp4_scaled still beat our tests in almost every aspect except for utilization. We can see that the experiments have started to pass our SLA thresholds starting with 0.5ms and continuing to 0ms.
