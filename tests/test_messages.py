from live_commentator.commentary import Commentary
from live_commentator.messages import CommentaryMessage, MatchEventMessage
from live_commentator.pricing import TokenUsage
from live_commentator.statsbomb.models import StatsBombEvent

MATCH_ID = 8658


def test_match_event_message_survives_json_round_trip(
    sample_events: list[StatsBombEvent],
) -> None:
    for event in sample_events:
        message = MatchEventMessage(match_id=MATCH_ID, event=event)

        restored = MatchEventMessage.model_validate_json(message.model_dump_json())

        assert restored == message
        assert type(restored.event) is type(message.event)


def test_commentary_message_survives_json_round_trip() -> None:
    message = CommentaryMessage(
        match_id=MATCH_ID,
        event_id="test-event-id",
        commentary=Commentary(
            text="Mbappe scores from 25 meters!",
            importance=5,
            model="test-model",
            usage=TokenUsage(input_tokens=57, output_tokens=35, thinking_tokens=0),
            cost_usd=0.0001,
        ),
    )

    restored = CommentaryMessage.model_validate_json(message.model_dump_json())

    assert restored == message
