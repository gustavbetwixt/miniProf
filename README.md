
## Tom's Log

- psql -h 127.0.0.1 -p 5432 -U postgres -d miniProf

### Seeding

```bash
┌──[qubis@raspberrypi]─[~/projects/miniProf] (master)
└─$ uv run --env-file .env src/miniprof/entities/seeds/prompt_events.py
Thread finished in 12.9512 seconds
Thread finished in 13.5535 seconds
Thread finished in 13.7063 seconds
Thread finished in 13.8922 seconds
Thread finished in 14.2132 seconds
Thread finished in 14.7169 seconds
Thread finished in 15.1449 seconds
Thread finished in 15.3727 seconds
Thread finished in 15.5180 seconds
Thread finished in 15.9299 seconds
Execution time: 15.9608 seconds.
```

With the process pool execution, seeding was dropped from ~69 seconds to ~15
The initial gaps for the seeding were:

- Each PSQL connection allows for one COPY to run at a time, even with threads everything was being serialized
- Even if giving each thread its own connection the function used Faker and choices methods which run 100% on the CPU, the GIL when reaching
  those methods was blocking its usage for other threads

Solution:

- Use processes each process has its own PSQL connection, the main process runs the Faker methods, the others just pick from the pre generated data
- Another improvement was using timedelta for computing timestamps
- add the __main__ guard required by windows and OSX for the processes pool executor, child processes do not re run the table setup

## Queries

```sql
-- mentions in the last 30 days per brand
EXPLAIN (ANALYZE, BUFFERS)
WITH recent_events AS (
    SELECT
        created_at::date AS event_date,
        brand_mentioned
    FROM prompt_events
    WHERE created_at > NOW() - INTERVAL '30 days'
),
month_events AS (
    SELECT
        event_date,
        COUNT(*) AS full_load
    FROM recent_events
    GROUP BY event_date
)
SELECT
    brand,
    re.event_date,
    COUNT(*) AS appearances,
    ROUND((COUNT(*) * 100.0) / NULLIF(me.full_load, 0), 2) AS representation
FROM recent_events re
JOIN month_events me ON me.event_date = re.event_date
CROSS JOIN LATERAL unnest(re.brand_mentioned) AS brand
GROUP BY brand, re.event_date, me.full_load
ORDER BY re.event_date DESC, appearances DESC, brand ASC; \g q1.txt
```

```sql
-- Top 10 cited domains per model family
EXPLAIN (ANALYZE, BUFFERS)
WITH domain_counts AS (
    SELECT
        model_family,
        domain,
        COUNT(*) AS appearances,
        ROW_NUMBER() OVER (
            PARTITION BY model_family
            ORDER BY COUNT(*) DESC, domain ASC
        ) AS rn
    FROM prompt_events
    CROSS JOIN LATERAL unnest(cited_domain) AS domain
    GROUP BY model_family, domain
)
SELECT
    model_family,
    domain,
    appearances
FROM domain_counts
WHERE rn <= 10
ORDER BY model_family, appearances DESC, domain ASC;
```

```sql
-- p95 latency and error rate per model family
EXPLAIN (ANALYZE, BUFFERS)
WITH error_rate as (
select 
  model_family,
  PERCENTILE_DISC(0.95) WITHIN GROUP (ORDER BY latency_ms) as p95,
  COUNT(*) as total_requests,
  COUNT(*) FILTER (where status >= 400) as errors
from prompt_events
group by model_family
)
select model_family,
total_requests,
errors,
p95,
round((errors * 100.0) / NULLIF(total_requests, 0), 2) as error_rate
from error_rate;
```
