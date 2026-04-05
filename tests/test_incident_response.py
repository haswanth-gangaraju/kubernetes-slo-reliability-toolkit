"""
Tests for Incident Response Severity Classifier
"""

import pytest
from slo.incident_response import (
    Severity,
    classify_incident,
    multi_window_alert,
)


class TestClassifyIncident:
    def test_critical_fast_burn(self):
        """14.4x burn rate should trigger P1."""
        result = classify_incident(
            burn_rate=14.4,
            error_budget_remaining_pct=80.0,
            time_to_exhaustion_hours=2.0,
            service="commerce-api",
        )
        assert result.severity == Severity.CRITICAL
        assert result.should_page is True
        assert result.should_freeze_deployments is True

    def test_critical_budget_exhausted(self):
        """0% budget remaining should be P1 regardless of burn rate."""
        result = classify_incident(
            burn_rate=0.5,
            error_budget_remaining_pct=0.0,
        )
        assert result.severity == Severity.CRITICAL
        assert result.should_freeze_deployments is True

    def test_high_severity(self):
        """6x burn rate should trigger P2 High."""
        result = classify_incident(
            burn_rate=6.0,
            error_budget_remaining_pct=50.0,
        )
        assert result.severity == Severity.HIGH
        assert result.should_page is True
        assert result.should_freeze_deployments is False

    def test_medium_severity(self):
        """3x burn rate should trigger P3 Medium."""
        result = classify_incident(
            burn_rate=3.0,
            error_budget_remaining_pct=70.0,
        )
        assert result.severity == Severity.MEDIUM
        assert result.should_page is False

    def test_low_severity(self):
        """1.5x burn rate should trigger P4 Low."""
        result = classify_incident(
            burn_rate=1.5,
            error_budget_remaining_pct=90.0,
        )
        assert result.severity == Severity.LOW
        assert result.should_page is False

    def test_ok_status(self):
        """0.5x burn rate should be OK."""
        result = classify_incident(
            burn_rate=0.5,
            error_budget_remaining_pct=95.0,
        )
        assert result.severity == Severity.OK
        assert result.should_page is False
        assert result.should_freeze_deployments is False

    def test_low_budget_triggers_freeze(self):
        """< 10% budget remaining should trigger deployment freeze even at low burn."""
        result = classify_incident(
            burn_rate=1.2,
            error_budget_remaining_pct=5.0,
        )
        assert result.should_freeze_deployments is True

    def test_summary_contains_severity(self):
        """Summary should contain severity code."""
        result = classify_incident(burn_rate=14.4, error_budget_remaining_pct=80.0)
        summary = result.summary()
        assert "P1" in summary

    def test_runbook_url_contains_service(self):
        """Runbook URL should include service name for P1/P2."""
        result = classify_incident(
            burn_rate=14.4,
            error_budget_remaining_pct=80.0,
            service="subscriptions-api",
        )
        assert "subscriptions-api" in result.runbook

    def test_p3_has_no_page_action(self):
        """P3 incidents should not include page instructions."""
        result = classify_incident(burn_rate=3.5, error_budget_remaining_pct=60.0)
        page_actions = [a for a in result.actions if "Page" in a or "PAGE" in a]
        assert len(page_actions) == 0


class TestMultiWindowAlert:
    def test_alert_fires_when_both_windows_exceed(self):
        """Alert should fire only when BOTH short and long windows exceed threshold."""
        result = multi_window_alert(
            burn_rate_short=15.0,
            burn_rate_long=14.5,
            threshold=14.4,
            short_window="5m",
            long_window="1h",
        )
        assert result["fires"] is True
        assert result["short_exceeds_threshold"] is True
        assert result["long_exceeds_threshold"] is True

    def test_alert_suppressed_short_only(self):
        """Alert should NOT fire if only the short window exceeds threshold."""
        result = multi_window_alert(
            burn_rate_short=20.0,
            burn_rate_long=3.0,
            threshold=14.4,
            short_window="5m",
            long_window="1h",
        )
        assert result["fires"] is False
        assert result["long_exceeds_threshold"] is False

    def test_alert_suppressed_long_only(self):
        """Alert should NOT fire if only the long window exceeds threshold."""
        result = multi_window_alert(
            burn_rate_short=5.0,
            burn_rate_long=20.0,
            threshold=14.4,
            short_window="5m",
            long_window="1h",
        )
        assert result["fires"] is False
        assert result["short_exceeds_threshold"] is False

    def test_slow_burn_threshold(self):
        """6x slow burn alert should fire correctly."""
        result = multi_window_alert(
            burn_rate_short=7.0,
            burn_rate_long=6.5,
            threshold=6.0,
            short_window="30m",
            long_window="6h",
        )
        assert result["fires"] is True

    def test_result_contains_threshold(self):
        """Result should report the threshold used."""
        result = multi_window_alert(
            burn_rate_short=1.0,
            burn_rate_long=1.0,
            threshold=14.4,
            short_window="5m",
            long_window="1h",
        )
        assert result["threshold"] == 14.4
