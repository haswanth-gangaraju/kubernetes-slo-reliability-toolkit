"""
Tests for SLO Error Budget Calculator
"""

import pytest
from slo.error_budget import ErrorBudget


class TestErrorBudget:
    def test_availability_within_slo(self):
        """99.95% availability against 99.9% target should have budget remaining."""
        budget = ErrorBudget(
            slo_name="test-availability",
            target_pct=99.9,
            window_days=30,
            good_events=9_995_000,
            total_events=10_000_000,
        )
        assert budget.availability_pct == pytest.approx(99.95, rel=1e-4)
        assert budget.remaining_budget_pct > 0
        assert not budget.is_exhausted()

    def test_availability_slo_breached(self):
        """98% availability against 99.9% target should exhaust budget."""
        budget = ErrorBudget(
            slo_name="test-availability",
            target_pct=99.9,
            window_days=30,
            good_events=9_800_000,
            total_events=10_000_000,
        )
        assert budget.is_exhausted()
        assert budget.remaining_budget_pct < 0

    def test_burn_rate_calculation(self):
        """Burn rate should be 1.0 when consuming budget at exactly target rate."""
        # 0.1% error rate against 0.1% budget = 1x burn rate
        total = 1_000_000
        budget = ErrorBudget(
            slo_name="test",
            target_pct=99.9,
            window_days=30,
            good_events=total - 1000,  # exactly 0.1% failures
            total_events=total,
        )
        assert budget.burn_rate == pytest.approx(1.0, rel=1e-2)

    def test_fast_burn_rate(self):
        """14.4x burn rate should trigger fast-burn alert threshold."""
        total = 1_000_000
        # 0.1% budget * 14.4 = 1.44% error rate
        errors = int(total * 0.0144)
        budget = ErrorBudget(
            slo_name="test",
            target_pct=99.9,
            window_days=30,
            good_events=total - errors,
            total_events=total,
        )
        assert budget.burn_rate >= 14.0

    def test_error_budget_pct(self):
        """Error budget % should be complement of SLO target."""
        budget = ErrorBudget("t", 99.9, 30, 999000, 1000000)
        assert budget.error_budget_pct == pytest.approx(0.1, rel=1e-6)

    def test_allowed_failures_calculation(self):
        """Allowed failures should be correct fraction of total events."""
        total = 1_000_000
        budget = ErrorBudget("t", 99.9, 30, total - 500, total)
        assert budget.allowed_failures == 1000  # 0.1% of 1M

    def test_summary_output(self):
        """Summary should include key fields."""
        budget = ErrorBudget("api-availability", 99.9, 30, 999000, 1000000)
        summary = budget.summary()
        assert "api-availability" in summary
        assert "99.9" in summary
        assert "Burn Rate" in summary
