"""
    **Generator:** Write a Python script that produces 1M fake rows with some skew, like a few brands and domains dominating.
    Load them however you want first. If it's painfully slow, that's your first wall,
    and [COPY](https://www.postgresql.org/docs/current/sql-copy.html) is where to look.

- **Queries:** Run these 3 with
    [EXPLAIN ANALYZE](https://www.postgresql.org/docs/current/using-explain.html) and save the plans and timings in the README:
    1. Brand mention share per day for the last 30 days
    2. Top 10 cited domains per model family
    3. p95 latency and error rate per model family

    Before you write the schema, jot down why you care about each query: what a Profound customer would actually do with that answer.
"""

import psycopg
import sys
import time

from datetime import timezone
from faker import Faker
from random import randint, choices
from os import environ

start = time.perf_counter()

fake = Faker("en_US")
conn_info = f"dbname={environ.get('POSTGRES_DB')} user=postgres password={environ.get('POSTGRES_PASSWORD')} host=localhost port=5432"

model_families = [
    "Anthropic",
    "OpenAI",
    "Grok",
    "Kimi",
    "GLM",
    "Gemini",
    "K2",
    "DeepSeek",
]

brands = [fake.company() for _ in range(50)]

brand_weights = [randint(1, 50) for _ in range(50)]

domains = [fake.domain_name(randint(1, 3)) for _ in range(50)]

domain_weights = [randint(1, 50) for _ in range(50)]

with psycopg.connect(conn_info) as conn:
    # load tables and idx if not loaded
    try:
        with open("src/miniprof/entities/prompt_events.sql", "r") as table_sql:
            statement = table_sql.read()
    except FileNotFoundError:
        print("prompt_events sql file missing.")
        sys.exit(1)
    with conn.cursor() as cur:
        cur.execute(statement)
        # seed
        inserts = 0
        with cur.copy(
            "COPY prompt_events (created_at, model_family, prompt_text, cited_domain, brand_mentioned, latency_ms, status) FROM STDIN"
        ) as copy:
            while inserts < 1_000_000:
                created_at = fake.date_time_between(
                    start_date="-2y", end_date="now", tzinfo=timezone.utc
                )
                model_family = choices(
                    model_families, weights=[35, 30, 20, 2, 3, 5, 3, 2], k=1
                )[0]
                brand_mentioned = list(
                    set(choices(brands, weights=brand_weights, k=randint(1, 3)))
                )
                prompt_text = fake.sentence()
                cited_domain = list(
                    set(choices(domains, weights=domain_weights, k=randint(1, 4)))
                )
                latency_ms = round(randint(200, 30_000), 3)
                status = choices(
                    [200, 400, 500, 524, 401], weights=[80, 7, 8, 2, 3], k=1
                )[0]
                copy.write_row(
                    (
                        created_at,
                        model_family,
                        prompt_text,
                        cited_domain,
                        brand_mentioned,
                        latency_ms,
                        status,
                    )
                )
                inserts += 1
        conn.commit()

end = time.perf_counter()
print(f"Execution time: {end - start:.4f} seconds.")
