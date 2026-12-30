CREATE TABLE IF NOT EXISTS prompt_events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  model_family varchar(255) NOT NULL,
  prompt_text text NOT NULL,
  brand_mentioned text[][],
  cited_domain text[][],
  latency_ms int,
  status int
);

