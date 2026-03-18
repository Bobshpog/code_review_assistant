"""Eval-specific pytest configuration — only runs when explicitly targeted."""

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "eval: eval framework tests (never auto-discovered)")
    config.addinivalue_line("markers", "eval_live: requires real LLM API")
