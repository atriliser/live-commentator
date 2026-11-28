import pytest

from live_commentator.pricing import ModelPrice, cost_usd

FLASH_LITE = ModelPrice(input_per_million=0.30, output_per_million=2.50)


def test_cost_of_real_call() -> None:
    assert cost_usd(47, 27, 0, FLASH_LITE) == pytest.approx(0.0000816)


def test_thinking_tokens_are_billed_at_output_price() -> None:
    assert cost_usd(0, 0, 1_000_000, FLASH_LITE) == pytest.approx(2.50)


def test_empty_call_costs_nothing() -> None:
    assert cost_usd(0, 0, 0, FLASH_LITE) == pytest.approx(0.0)
