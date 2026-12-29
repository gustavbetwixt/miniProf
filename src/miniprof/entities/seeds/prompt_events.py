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

from faker import Faker
from random import randint, uniform, choice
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
        conn.commit()
        # seed
        inserts = []
        while len(inserts) < 1_000_000:
            model_family = f"'{choice(model_families)}'"
            brand_mentioned = ", ".join(
                [f"'{fake.company()}'" for _ in range(randint(1, 4))]
            )
            prompt_text = f"'{fake.sentence()}'"
            cited_domain = ", ".join(
                [f"'{fake.domain_name(randint(1, 3))}'" for _ in range(randint(1, 4))]
            )
            latency_ms = round(uniform(0.2, 30), 3)
            status = choice([200, 400, 500, 524, 401])
            insert = f"""INSERT INTO prompt_events (model_family, prompt_text, cited_domain, brand_mentioned, latency_ms, status) VALUES ({model_family}, {prompt_text}, ARRAY[{cited_domain}], ARRAY[{brand_mentioned}], {latency_ms}, {status});"""
            inserts.append(insert)

        cur.execute("\n".join(inserts))
        conn.commit()
