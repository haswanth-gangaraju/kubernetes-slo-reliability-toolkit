"""
Incident Response Severity Classifier

Classifies incidents based on SLO burn rate, error budget consumed,
and customer impact. Produces actionable runbook recommendations.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Severity(str, Enum):
    CRITICAL = "P1"   # Page immediately — full error budget burn in hours
    HIGH = "P2"       # Page within 15 minutes
    MEDIUM = "P3"     # Create ticket — no immediate page
    LOW = "P4"        # Log and monitor
    OK = "OK"         # No action required


@dataclass
class IncidentClassification:
    severity: Severity
    burn_rate: float
    error_budget_remaining_pct: float
    time_to_exhaustion_hours: Optional[float]
    actions: list[str] = field(default_factory=list)
    runbook: Optional[str] = None

    @property
    def should_page(self) -> bool:
        return self.severity in (Severity.CRITICAL, Severity.HIGH)

    @property
    def should_freeze_deployments(self) -> bool:
        return self.error_budget_remaining_pct < 10.0 or self.severity == Severity.CRITICAL

    def summary(self) -> str:
        lines = [
            f"Severity: {self.severity.value}",
            f"Burn Rate: {self.burn_rate:.2f}x",
            f"Error Budget Remaining: {self.error_budget_remaining_pct:.1f}%",
        ]
        if self.time_to_exhaustion_hours is not None:
            lines.append(f"Time to Exhaustion: {self.time_to_exhaustion_hours:.1f}h")
        if self.should_page:
            lines.append("ACTION: PAGE ON-CALL IMMEDIATELY")
        if self.should_freeze_deployments:
            lines.append("ACTION: FREEZE ALL DEPLOYMENTS")
        for action in self.actions:
            lines.append(f"  - {action}")
        if self.runbook:
            lines.append(f"Runbook: {self.runbook}")
        return "\n".join(lines)


def classify_incident(
    burn_rate: float,
    error_budget_remaining_pct: float,
    time_to_exhaustion_hours: Optional[float] = None,
    service: str = "unknown",
) -> IncidentClassification:
    """
    Classify an incident based on Google SRE multi-window burn rate methodology.

    Burn rate thresholds:
    - >= 14.4x  -> P1 Critical (exhausts budget in ~2h)
    - >= 6.0x   -> P2 High (exhausts budget in ~5d if sustained)
    - >= 3.0x   -> P3 Medium (elevated consumption)
    - >= 1.0x   -> P4 Low (consuming at or above target rate)
    - < 1.0x    -> OK
    """
    actions = []

    if burn_rate >= 14.4 or error_budget_remaining_pct <= 0:
        severity = Severity.CRITICAL
        actions = [
            "Page on-call engineer immediately via PagerDuty",
            "Declare P1 incident and start war-room bridge",
            "Freeze all deployments and configuration changes",
            "Escalate to engineering lead within 15 minutes",
            "Enable traffic throttling/circuit breaker if applicable",
        ]
        runbook = f"https://wiki.example.com/runbooks/{service}-p1-response"
    elif burn_rate >= 6.0:
        severity = Severity.HIGH
        actions = [
            "Page on-call engineer within 15 minutes",
            "Open P2 incident ticket",
            "Review recent deployments for regression",
            "Evaluate partial rollback if deployment-related",
        ]
        runbook = f"https://wiki.example.com/runbooks/{service}-p2-response"
    elif burn_rate >= 3.0:
        severity = Severity.MEDIUM
        actions = [
            "Create Jira ticket for SRE team",
            "Review error logs for error pattern",
            "Monitor for escalation to P2",
        ]
        runbook = f"https://wiki.example.com/runbooks/{service}-p3-response"
    elif burn_rate >= 1.0:
        severity = Severity.LOW
        actions = [
            "Log event and continue monitoring",
            "Review in next SRE weekly meeting",
        ]
        runbook = None
    else:
        severity = Severity.OK
        actions = ["No action required"]
        runbook = None

    return IncidentClassification(
        severity=severity,
        burn_rate=burn_rate,
        error_budget_remaining_pct=error_budget_remaining_pct,
        time_to_exhaustion_hours=time_to_exhaustion_hours,
        actions=actions,
        runbook=runbook,
    )


def multi_window_alert(
    burn_rate_short: float,
    burn_rate_long: float,
    threshold: float,
    short_window: str,
    long_window: str,
) -> dict:
    """
    Evaluate a multi-window burn rate alert.

    Google SRE recommends requiring BOTH a short and long window to exceed
    the threshold to reduce false positives.

    Returns dict with alert status and details.
    """
    short_exceeds = burn_rate_short > threshold
    long_exceeds = burn_rate_long > threshold
    fires = short_exceeds and long_exceeds

    return {
        "fires": fires,
        "short_window": short_window,
        "short_burn_rate": burn_rate_short,
        "short_exceeds_threshold": short_exceeds,
        "long_window": long_window,
        "long_burn_rate": burn_rate_long,
        "long_exceeds_threshold": long_exceeds,
        "threshold": threshold,
        "reason": (
            f"Both {short_window} ({burn_rate_short:.2f}x) and "
            f"{long_window} ({burn_rate_long:.2f}x) exceed {threshold}x threshold"
        ) if fires else (
            f"Alert suppressed: requires both windows to exceed {threshold}x"
        ),
    }
