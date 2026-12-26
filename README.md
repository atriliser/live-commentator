# Live Match AI Commentator

A multi-agent system for live football commentary.

Historical matches from [StatsBomb Open Data](https://github.com/statsbomb/open-data) are replayed into Kafka as a live feed. The goal (v1.0) is real-time LLM commentary in several languages with triage, critique and translation agents, plus pre-match analysis.

## Status: v0.3

The LLM comments on the key moments of a match, live in the browser:

- a replayer publishes match events to Kafka at configurable speed;
- a commentator service picks the key events (goals, shots, substitutions, start and end of each half), asks an LLM for one sentence about each, and publishes it to a separate topic;
- a FastAPI service streams events and commentary to the browser via Server-Sent Events, with model, tokens and cost for every comment;
- prompts are versioned text files, and the system prompt is cached, which cuts the cost of a comment by about half;
- the whole stack starts with one `docker compose up`.

The commentator is a fixed workflow step, not an agent yet: it has no tools and makes no decisions about what to do next.

## Architecture

```
replay ──► Kafka (match-events) ──┬──────────────────────────────► api ──► SSE ──► browser
                                  └──► commentator ◄──► LLM         ▲
                                            └──► Kafka (match-commentary)
```

- `replay` reads a StatsBomb events file and publishes events with the original timing (sped up).
- `commentator` tracks the score, filters events and calls the LLM one event at a time. If a call fails, that comment is logged and skipped.
- `api` runs one Kafka consumer per topic and fans items out to every connected client. Each client has a bounded queue, and a slow client loses items instead of slowing down everyone.
- Kafka message key is `match_id`, so messages of a match stay ordered within each topic. Order between the two topics is not guaranteed; the page links a comment to its event by `event_id`.

## Quick start

Requirements: Docker with Compose (on macOS, for example, Colima) and an [OpenRouter](https://openrouter.ai/) API key.

1. Download the match events (World Cup 2018 final, France – Croatia):

   ```bash
   mkdir -p data/raw
   curl -o data/raw/8658.json https://raw.githubusercontent.com/statsbomb/open-data/master/data/events/8658.json
   ```

2. Create `.env` and set `OPENROUTER_API_KEY` in it (Compose does not start without this file):

   ```bash
   cp .env.example .env
   ```

3. Start everything:

   ```bash
   docker compose up --build
   ```

4. Open http://127.0.0.1:8000/ within 15 seconds: the replay starts after a short delay, and the page shows only what arrives after it connects.

Every start replays the match and calls the LLM about 33 times, which costs about $0.0026 with Claude Haiku 5.5.

Stop: `Ctrl+C`, then `docker compose down`.

## Prompt and prompt caching

Prompts live in `src/live_commentator/prompts/`, one file per version. Everything that code can compute (who leads and by how many goals, whose goalkeeper made the save) goes to the LLM as ready text, so the model does not have to work it out.

The system prompt is the same for every event, so it is sent with a cache breakpoint. The event text changes every time and comes after it. All requests share one OpenRouter `session_id`, which keeps them on one provider with a warm cache.

Measured on the 33 key events of the match, Claude Haiku 5.5 via OpenRouter, 2026-12-27:

| Variant | Avg input tokens | Cached input | Cache hits | Avg cost per comment | Cost per match | p50 | p95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| No cache | 1450 | 0% | 0 of 33 | $0.0001698 | $0.00560 | 0.94 s | 1.29 s |
| With cache | 1450 | 76% | 26 of 33 | $0.0000779 | $0.00257 | 0.92 s | 1.14 s |

Caching cuts the cost by 54%. Median latency is practically the same: the prompt is short, so there is little input processing to save. The measurement sends events without pauses. A cache entry lives for 5 minutes after its last use, so a match at real speed has fewer hits.

Reproduce (66 LLM calls, less than $0.01):

```bash
uv run --env-file .env python -m live_commentator.cache_benchmark
```

## Configuration

| Variable | Default | Used by |
| --- | --- | --- |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | api, commentator, replay |
| `KAFKA_TOPIC` | `match-events` | api, commentator, replay |
| `KAFKA_COMMENTARY_TOPIC` | `match-commentary` | api, commentator |
| `COMMENTATOR_PROVIDER` | `openrouter` | commentator |
| `MATCH_ID` | `8658` | replay |
| `REPLAY_SPEEDUP` | `60.0` | replay |
| `REPLAY_START_DELAY_SECONDS` | `0` (`15` in compose) | replay |

API keys, model names and prices are set in `.env`, see `.env.example`.

Kafka has two listeners: `localhost:9092` for clients on the host and `kafka:19092` for containers in the compose network.

## Known limitations

- The score is kept in memory: restarting `commentator` during a match loses it.
- Restart `commentator` before replaying the same match again, otherwise the old score continues.
- A new browser tab does not see earlier events or comments.
- The LLM sometimes adds details that are not in the event data, such as how a save was made. There is no critique step yet.
- Cache counters are read only for OpenRouter; for Gemini they are always 0.

## Development

Requirements: Python 3.13, [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run ruff format && uv run ruff check && uv run mypy src tests && uv run pytest
```

Run the services on the host, each in its own terminal (Kafka from compose). Start `commentator` before `replay`, because it reads only new events:

```bash
docker compose up -d kafka kafka-init
uv run uvicorn live_commentator.api_app:app --reload
uv run --env-file .env python -m live_commentator.commentator_app
uv run python -m live_commentator.replay_app
```

## Data

Match data: [StatsBomb Open Data](https://github.com/statsbomb/open-data). Data source: StatsBomb.

The data is not committed to this repository; see Quick start for how to download it.