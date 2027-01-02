from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

import aio_tools.checks.schedule
import aio_tools.model

# The py4kids repository root (design 014: usaaio's tests/ moved to aio_tools/tests/, so the
# usaaio `Path(__file__).parents[1]` repo root is now parents[2]). Test modules import it
# with `from conftest import ROOT`.
ROOT = Path(__file__).resolve().parents[2]

# The B2-020 deferred solution policy was live only through 2026-09-30.
# Tests that exercise the live-policy path pin every live-clock read on that
# path (manifest loading and the Book 2 schedule's policy check) inside the
# window so they stay meaningful after the policy expired.
DEFERRED_POLICY_WINDOW_NOW = datetime(2026, 9, 15, 12, tzinfo=UTC)


class _DeferredPolicyWindowDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        if tz is None:
            return DEFERRED_POLICY_WINDOW_NOW.replace(tzinfo=None)
        return DEFERRED_POLICY_WINDOW_NOW.astimezone(tz)


@pytest.fixture
def deferred_policy_window(monkeypatch: pytest.MonkeyPatch) -> None:
    for module in (aio_tools.model, aio_tools.checks.schedule):
        monkeypatch.setattr(module, "datetime", _DeferredPolicyWindowDatetime)
