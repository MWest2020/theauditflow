"""Screen texts that once claimed more than was true. The page is one English catalog,
web/src/strings.ts; these pin the corrected sentences."""

from pathlib import Path

STRINGS = (Path(__file__).resolve().parents[1] / "web/src/strings.ts").read_text(encoding="utf-8")


def test_masking_off_names_the_configured_provider_and_promises_nothing_about_it() -> None:
    assert (
        'offLead: "Off: the document text goes as written to the configured model provider. '
        'Switch it on to mask first.",'
    ) in STRINGS
    assert 'offProviderLink: "Which provider: Models and tokens",' in STRINGS
    for claim in ("inside the EU", "without retention"):
        assert claim not in STRINGS


def test_the_first_scan_says_how_long_it_takes() -> None:
    # Measured with a real model on the demo set: 192 to 212 seconds.
    assert "Takes a few minutes on the demo set." in STRINGS
