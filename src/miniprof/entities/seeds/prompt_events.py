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
from concurrent.futures import ProcessPoolExecutor
from datetime import timezone, datetime, timedelta
from faker import Faker
from random import randint, choices
from os import environ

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
sentences = [fake.sentence() for _ in range(5_000)]


def seed_rows(_worker_id):
    start = time.perf_counter()
    now = datetime.now(timezone.utc)
    two_years_secs = 2 * 365 * 86400
    with psycopg.connect(conn_info) as conn:
        with conn.cursor() as cursor:
            with cursor.copy(
                "COPY prompt_events (created_at, model_family, prompt_text, cited_domain, brand_mentioned, latency_ms, status) FROM STDIN"
            ) as copy:
                for _ in range(250_000):
                    created_at = now - timedelta(seconds=randint(0, two_years_secs))
                    model_family = choices(
                        model_families, weights=[35, 30, 20, 2, 3, 5, 3, 2], k=1
                    )[0]
                    brand_mentioned = list(
                        set(choices(brands, weights=brand_weights, k=randint(1, 3)))
                    )
                    prompt_text = choices(sentences, k=1)[0]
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
        conn.commit()
    print(f"Thread finished in {time.perf_counter() - start:.4f} seconds")


# table def``

if __name__ == "__main__":
    try:
        with open("src/miniprof/entities/prompt_events.sql", "r") as table_sql:
            statement = table_sql.read()
    except FileNotFoundError:
        print("prompt_events sql file missing.")
        sys.exit(1)

    with psycopg.connect(conn_info) as conn:
        with conn.cursor() as cur:
            cur.execute(statement)
            conn.commit()

    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(seed_rows, range(4)))

    print(f"Execution time: {time.perf_counter() - start:.4f} seconds.")
