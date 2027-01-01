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


def test_the_standards_screen_never_invites_loading_a_licensed_iso_or_nen_standard() -> None:
    # ISO's licence terms and NEN's terms of sale forbid giving the text to an AI service (ADR 0015).
    for gone in ("hold a licence for", "usually not the case", "Prefer your own standard"):
        assert gone not in STRINGS
    assert (
        "The text of an ISO or NEN standard is not allowed here without a separate AI licence from ISO or NEN."
        in STRINGS
    )
    assert "Planned: your own questions per clause, in your own words" in STRINGS
