"""Shared fixtures. Tests never reach a real model and never need an API key."""
import pytest
from pydantic_ai import models

from sdm import inbox
from sdm.company import Company, load_company

models.ALLOW_MODEL_REQUESTS = False

# The replay tests are about the five stories, so they see no live items, also at collection time
# (some tests list the stories when they are imported). Tests about live items ask for with_live_runs.
_REAL_LIVE_RUNS = inbox.live_runs
inbox.live_runs = lambda: []


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("SDM_PROVIDER", raising=False)
    monkeypatch.setenv("PYDANTIC_AI_NO_BANNER", "1")
    # main() functions load .env; tests must never read the local key.
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: False)


@pytest.fixture(scope="session")
def company() -> Company:
    return load_company()


@pytest.fixture
def with_live_runs(monkeypatch):
    """The live items the team ran with sdm run-item (data/runs/live), for the tests about them."""
    import streamlit as st

    monkeypatch.setattr(inbox, "live_runs", _REAL_LIVE_RUNS)
    st.cache_data.clear()
    yield
    st.cache_data.clear()
