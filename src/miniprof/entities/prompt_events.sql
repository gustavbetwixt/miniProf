CREATE TABLE IF NOT EXISTS prompt_events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  model_family varchar(255) NOT NULL,
  prompt_text text NOT NULL,
  brand_mentioned text[][],
  cited_domain text[][],
  latency_ms int,
  status varchar(3)
);

CREATE INDEX IF NOT EXISTS idx_prompt_events_brands_gin ON prompt_events USING GIN (brand_mentioned);
CREATE INDEX IF NOT EXISTS idx_prompt_events_domains_gin ON prompt_events USING GIN (cited_domain);
