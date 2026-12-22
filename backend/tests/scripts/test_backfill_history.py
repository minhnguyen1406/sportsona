"""Tests for the paced history backfill's retry and skip logic."""

from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock

import pytest

from app.models import RaceResult
from scripts import backfill_history as bf
from tests._seed import make_circuit, make_constructor, make_driver, make_race, make_race_result, make_season


@pytest.fixture(autouse=True)
def no_sleep(mocker):
    """The real script waits minutes between retries; tests must not."""
    return mocker.patch.object(bf.time, "sleep")


def _run(work, *, gaps, max_retries=3):
    bf.run_unit("unit", work, db=MagicMock(), pause=0, backoff=600, max_retries=max_retries, gaps=gaps)


class TestIsThrottled:
    @pytest.mark.parametrize("message", [
        "any API: 500 calls/h",
        "429 Client Error: Too Many Requests",
        "Invalid request to Ergast (https://api.jolpi.ca/ergast/f1/2025/24/driverStandings.json)",
    ])
    def test_rate_limit_messages(self, message):
        assert bf.is_throttled(RuntimeError(message))

    def test_empty_response_counts_as_throttling(self):
        assert bf.is_throttled(bf.EmptyResponse("no results returned"))

    def test_ordinary_errors_do_not(self):
        assert not bf.is_throttled(ValueError("Race not found: 2024 round 99"))


class TestRunUnit:
    def test_retries_after_throttle_then_succeeds(self, no_sleep):
        work = MagicMock(side_effect=[RuntimeError("any API: 500 calls/h"), 22])
        gaps: list[str] = []

        _run(work, gaps=gaps)

        assert work.call_count == 2
        assert gaps == []
        no_sleep.assert_any_call(600)

    def test_records_gap_when_throttle_never_clears(self):
        work = MagicMock(side_effect=RuntimeError("any API: 500 calls/h"))
        gaps: list[str] = []

        _run(work, gaps=gaps, max_retries=3)

        assert work.call_count == 4  # first try + 3 retries
        assert len(gaps) == 1

    def test_real_error_is_not_retried(self):
        work = MagicMock(side_effect=ValueError("Race not found"))
        gaps: list[str] = []

        _run(work, gaps=gaps)

        assert work.call_count == 1
        assert gaps == ["unit: Race not found"]

    def test_empty_response_gets_fewer_retries(self):
        """Empty can mean a session that never ran, so don't wait hours on it."""
        work = MagicMock(side_effect=bf.EmptyResponse("no qualifying rows returned"))
        gaps: list[str] = []

        _run(work, gaps=gaps, max_retries=5)

        assert work.call_count == 1 + bf._EMPTY_RETRIES


class TestBackfillSeason:
    def _season(self, db):
        """2014: two past rounds; round 1 already has results."""
        make_season(db, 2014)
        make_circuit(db)
        make_driver(db, "hamilton", "Lewis", "Hamilton")
        make_constructor(db, "mercedes", "Mercedes")
        r1 = make_race(db, season=2014, round_number=1, race_date=date(2014, 3, 16))
        make_race(db, season=2014, round_number=2, race_date=date(2014, 3, 30))
        make_race_result(db, race_id=r1.id, driver_id="hamilton", constructor_id="mercedes")
        db.commit()

    def test_only_asks_for_what_is_missing(self, db_session):
        self._season(db_session)
        labels: list[str] = []

        bf.backfill_season(db_session, MagicMock(), 2014, with_results=True, unit=lambda label, work: labels.append(label))

        assert "2014 R1 results" not in labels
        assert "2014 R2 results" in labels
        assert {"2014 R1 qualifying", "2014 R2 qualifying", "2014 standings"} <= set(labels)

    def test_placeholder_rows_count_as_missing(self, db_session):
        self._season(db_session)
        db_session.query(RaceResult).update({"position": None})
        db_session.commit()
        labels: list[str] = []

        bf.backfill_season(db_session, MagicMock(), 2014, with_results=True, unit=lambda label, work: labels.append(label))

        assert "2014 R1 results" in labels

    def test_entry_list_only_seasons_skip_results(self, db_session):
        self._season(db_session)
        labels: list[str] = []

        bf.backfill_season(db_session, MagicMock(), 2014, with_results=False, unit=lambda label, work: labels.append(label))

        assert labels == ["2014 schedule + entries"]
