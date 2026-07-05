PYTHON ?= python3
SEED_PYTHON := .venv/bin/python

.PHONY: up down seed seed-rich seed-large seed-scale counts health latency cost failures logs clean-demo-data seed-deps

up:
	docker compose up --build

down:
	docker compose down

.venv/bin/python:
	$(PYTHON) -m venv .venv

.venv/.seed-deps: .venv/bin/python
	$(SEED_PYTHON) -m pip install --upgrade pip
	$(SEED_PYTHON) -m pip install clickhouse-connect==0.8.6
	touch .venv/.seed-deps

seed-deps: .venv/.seed-deps

seed: .venv/.seed-deps
	$(SEED_PYTHON) scripts/seed_demo_data.py --traces 1000 --reset --seed 42

seed-rich: .venv/.seed-deps
	$(SEED_PYTHON) scripts/seed_demo_data.py --traces 10000 --failure-rate 0.08 --batch-size 5000 --reset --seed 42

seed-large seed-scale: .venv/.seed-deps
	$(SEED_PYTHON) scripts/seed_demo_data.py --target-spans 2000000 --failure-rate 0.08 --batch-size 10000 --reset --seed 42

counts:
	curl -s -u default:default --data-binary "SELECT count() AS total_spans, uniqExact(trace_id) AS total_traces, uniqExactIf(trace_id, status_code = 'ERROR') AS failed_traces, round(sumIf(estimated_cost_usd, span_type = 'llm'), 4) AS estimated_cost_usd FROM genai_observability.spans FORMAT JSONEachRow" http://localhost:8123/

health:
	curl -s http://localhost:8000/health

latency:
	curl -s -u default:default --data-binary "SELECT span_type, quantile(0.95)(duration_ms) AS p95_ms, quantile(0.99)(duration_ms) AS p99_ms FROM genai_observability.spans GROUP BY span_type ORDER BY p95_ms DESC" http://localhost:8123/

cost:
	curl -s -u default:default --data-binary "SELECT gen_ai_request_model, sum(total_tokens) AS tokens, sum(estimated_cost_usd) AS cost_usd FROM genai_observability.spans WHERE span_type = 'llm' GROUP BY gen_ai_request_model ORDER BY cost_usd DESC" http://localhost:8123/

failures:
	curl -s http://localhost:8000/api/clusters/failures

logs:
	docker compose logs -f backend frontend clickhouse

clean-demo-data:
	curl -s -u default:default --data-binary "ALTER TABLE genai_observability.spans DELETE WHERE is_demo = 1" http://localhost:8123/
