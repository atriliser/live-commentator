# Live Match AI Commentator

A multi-agent system for live football commentary.

Historical matches from [StatsBomb Open Data](https://github.com/statsbomb/open-data) are replayed into Kafka as a live feed. The goal (v1.0) is real-time LLM commentary in several languages with triage, critique and translation agents, plus pre-match analysis.

## Status: v0.2

The LLM comments on the key moments of a match, live in the browser:

- a replayer publishes match events to Kafka at configurable speed;
- a commentator service picks the key events (goals, shots, substitutions, start and end of each half), asks an LLM for one sentence about each, and publishes it to a separate topic;
- a FastAPI service streams events and commentary to the browser via Server-Sent Events, with model, tokens and cost for every comment;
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

Every start replays the match and calls the LLM about 33 times, which costs about $0.0023 with Claude Haiku 4.5-class pricing set in `.env`.

Stop: `Ctrl+C`, then `docker compose down`.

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
- The LLM sometimes adds details that are not in the event data. There is no critique step yet.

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