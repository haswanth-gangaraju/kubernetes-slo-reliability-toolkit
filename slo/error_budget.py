"""
SLO Error Budget Calculator

Calculates remaining error budget based on SLO target and observed availability.
Supports multiple SLO windows and burn rate calculations.
"""

import click
from dataclasses import dataclass
from typing import Optional
import datetime


@dataclass
class ErrorBudget:
    slo_name: str
    target_pct: float
    window_days: int
    good_events: int
    total_events: int

    @property
    def availability_pct(self) -> float:
        if self.total_events == 0:
            return 100.0
        return (self.good_events / self.total_events) * 100.0

    @property
    def error_budget_pct(self) -> float:
        """Error budget as percentage of total events allowed to fail."""
        return 100.0 - self.target_pct

    @property
    def allowed_failures(self) -> int:
        """Total allowed failure events in the window."""
        return round(self.total_events * (self.error_budget_pct / 100.0))

    @property
    def actual_failures(self) -> int:
        return self.total_events - self.good_events

    @property
    def remaining_budget_pct(self) -> float:
        """Remaining error budget as percentage of total budget."""
        if self.allowed_failures == 0:
            return 0.0
        remaining = self.allowed_failures - self.actual_failures
        return (remaining / self.allowed_failures) * 100.0

    @property
    def burn_rate(self) -> float:
        """Current burn rate relative to 1x (sustainable) rate."""
        if self.error_budget_pct == 0:
            return float('inf')
        actual_error_rate = (self.actual_failures / self.total_events) * 100.0 if self.total_events > 0 else 0.0
        return actual_error_rate / self.error_budget_pct

    def is_exhausted(self) -> bool:
        return self.actual_failures > self.allowed_failures

    def time_to_exhaustion_hours(self) -> Optional[float]:
        """Estimate hours until error budget exhaustion at current burn rate."""
        if self.burn_rate <= 1.0:
            return None  # Budget not burning faster than refill rate
        remaining_budget_events = self.allowed_failures - self.actual_failures
        if remaining_budget_events <= 0:
            return 0.0
        # Events per hour at current failure rate
        failure_rate_per_hour = self.actual_failures / (self.window_days * 24)
        if failure_rate_per_hour == 0:
            return None
        return remaining_budget_events / failure_rate_per_hour

    def summary(self) -> str:
        lines = [
            f"SLO: {self.slo_name}",
            f"Target: {self.target_pct}% over {self.window_days}d window",
            f"Observed Availability: {self.availability_pct:.4f}%",
            f"Error Budget Used: {self.actual_failures}/{self.allowed_failures} failures",
            f"Remaining Budget: {self.remaining_budget_pct:.1f}%",
            f"Burn Rate: {self.burn_rate:.2f}x",
        ]
        tte = self.time_to_exhaustion_hours()
        if tte is not None:
            lines.append(f"Time to Exhaustion: {tte:.1f}h at current rate")
        if self.is_exhausted():
            lines.append("STATUS: ERROR BUDGET EXHAUSTED — FREEZE DEPLOYMENTS")
        elif self.remaining_budget_pct < 10:
            lines.append("STATUS: WARNING — Less than 10% budget remaining")
        elif self.burn_rate > 14.4:
            lines.append("STATUS: CRITICAL BURN RATE — Page on-call immediately")
        elif self.burn_rate > 6.0:
            lines.append("STATUS: HIGH BURN RATE — Page on-call")
        elif self.burn_rate > 3.0:
            lines.append("STATUS: ELEVATED BURN RATE — Create ticket")
        else:
            lines.append("STATUS: OK — Within acceptable burn rate")
        return "\n".join(lines)


@click.command()
@click.option("--slo-name", default="availability", help="SLO name")
@click.option("--target", default=99.9, type=float, help="SLO target percentage (e.g. 99.9)")
@click.option("--window", default=30, type=int, help="Window in days")
@click.option("--good-events", default=None, type=int, help="Good event count")
@click.option("--total-events", default=None, type=int, help="Total event count")
@click.option("--requests-per-second", default=1000.0, type=float, help="RPS for simulation")
@click.option("--error-rate-pct", default=0.05, type=float, help="Current error rate % for simulation")
def main(slo_name, target, window, good_events, total_events, requests_per_second, error_rate_pct):
    """Calculate SLO error budget and burn rate."""
    if total_events is None:
        # Simulate based on RPS
        total_events = int(requests_per_second * window * 24 * 3600)

    if good_events is None:
        actual_failures = int(total_events * error_rate_pct / 100.0)
        good_events = total_events - actual_failures

    budget = ErrorBudget(
        slo_name=slo_name,
        target_pct=target,
        window_days=window,
        good_events=good_events,
        total_events=total_events,
    )
    print(budget.summary())


if __name__ == "__main__":
    main()
