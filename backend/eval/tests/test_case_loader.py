"""Tests for YAML case loading and validation."""

import pytest

from eval.case_loader import CASES_DIR, load_case, load_cases


class TestLoadCases:
    def test_cases_directory_exists(self):
        assert CASES_DIR.exists(), f"Cases directory missing: {CASES_DIR}"

    def test_all_yaml_files_load(self):
        """Every YAML file in cases/ must parse into a valid TestCase."""
        yaml_files = list(CASES_DIR.rglob("*.yaml"))
        assert len(yaml_files) >= 58, f"Expected >=58 YAML files, found {len(yaml_files)}"
        errors = []
        for path in yaml_files:
            try:
                load_case(path)
            except Exception as e:
                errors.append(f"{path.name}: {e}")
        assert not errors, f"Failed to load:\n" + "\n".join(errors)

    def test_all_cases_have_required_fields(self):
        cases = load_cases()
        for case in cases:
            assert case.id, f"Case missing id"
            assert case.category, f"Case {case.id} missing category"
            assert case.description, f"Case {case.id} missing description"
            assert case.snippets, f"Case {case.id} has no snippets"
            assert case.expected, f"Case {case.id} has no expected"

    def test_snippets_match_expected(self):
        """Every language in snippets should have a matching expected entry."""
        cases = load_cases()
        for case in cases:
            for lang in case.snippets:
                assert lang in case.expected, (
                    f"Case {case.id}: snippet for '{lang}' but no expected entry"
                )

    def test_filter_by_category(self):
        security_cases = load_cases(categories=["security"])
        assert all(c.category == "security" for c in security_cases)
        assert len(security_cases) >= 15

    def test_filter_by_language(self):
        cases = load_cases(languages=["python"])
        for case in cases:
            assert "python" in case.snippets
            assert len(case.snippets) == 1

    def test_filter_pattern(self):
        cases = load_cases(filter_pattern="security/sql_injection")
        assert len(cases) == 1
        assert cases[0].id == "security/sql_injection"

    def test_filter_pattern_wildcard(self):
        cases = load_cases(filter_pattern="security/*")
        assert len(cases) >= 15
        assert all("security" in c.id for c in cases)

    def test_empty_filter_returns_nothing(self):
        cases = load_cases(filter_pattern="nonexistent/*")
        assert len(cases) == 0
