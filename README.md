# Kubernetes SLO Reliability Toolkit

A production-grade Site Reliability Engineering toolkit for Kubernetes environments, providing automated SLI collection, SLO burn-rate alerting via Prometheus rules, Grafana dashboard templates, and multi-region chaos engineering scenarios.

## Overview

This toolkit implements SRE best practices for Kubernetes workloads, enabling platform teams to:
- Define and enforce SLIs and SLOs with error budget tracking
- Receive burn-rate alerts before SLO violations occur
- Visualise reliability metrics across multi-region deployments
- Simulate failure modes and validate automated recovery

## Features

- **SLI/SLO Framework**: Automated SLI collection from Prometheus metrics
- **Burn-Rate Alerting**: Multi-window burn-rate alerting rules following Google SRE book methodology
- **Grafana Dashboards**: Pre-built dashboards for availability, latency, and error rate SLOs
- **Chaos Engineering**: Kubernetes failure scenario scripts (pod eviction, zone failure, network partition)
- **Runbook Automation**: Automated incident runbooks with self-healing capabilities
- **Multi-Region Support**: Cross-region reliability metrics aggregation

## Tech Stack

- Kubernetes (EKS/GKE compatible)
- Prometheus & Prometheus Operator
- Grafana
- Python 3.11+
- Terraform (AWS EKS provisioning)
- Helm
- ArgoCD

## Project Structure

```
kubernetes-slo-reliability-toolkit/
├── slo/
│   ├── definitions/          # SLO YAML definitions
│   ├── prometheus_rules/     # Burn-rate alerting rules
│   └── error_budget.py       # Error budget calculator
├── dashboards/
│   └── grafana/              # Grafana dashboard JSON templates
├── chaos/
│   ├── pod_eviction.py       # Pod eviction simulation
│   ├── zone_failure.py       # AZ failure simulation
│   └── network_partition.py  # Network partition test
├── terraform/
│   └── eks_cluster/          # EKS cluster Terraform modules
├── scripts/
│   └── runbook_executor.py   # Automated runbook execution
├── tests/
│   └── test_slo_calculator.py
├── requirements.txt
└── .gitignore
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Calculate current error budget
python slo/error_budget.py --slo-name availability --target 99.9

# Apply Prometheus alerting rules
kubectl apply -f slo/prometheus_rules/

# Deploy Grafana dashboards
kubectl apply -f dashboards/grafana/

# Run chaos scenario (dry-run)
python chaos/pod_eviction.py --namespace production --dry-run
```

## SLO Definitions

SLOs are defined as YAML and applied to the cluster:

```yaml
# slo/definitions/api-availability.yaml
apiVersion: slo.example.com/v1
kind: ServiceLevelObjective
metadata:
  name: api-availability
spec:
  target: 99.9
  window: 30d
  indicator:
    type: availability
    selector:
      service: commerce-api
```

## Burn-Rate Alerting

Multi-window burn-rate alerts fire before the error budget is exhausted:

- **Page (fast burn)**: 5-minute + 1-hour window, 14.4x burn rate
- **Page (slow burn)**: 30-minute + 6-hour window, 6x burn rate
- **Ticket**: 2-hour + 1-day window, 3x burn rate
- **Warning**: 6-hour + 3-day window, 1x burn rate

## Chaos Engineering Scenarios

| Scenario | What It Tests | Recovery Validation |
|----------|--------------|---------------------|
| Pod Eviction | Deployment replica resilience | PodDisruptionBudget enforcement |
| Zone Failure | Multi-AZ failover | Cross-zone traffic rerouting |
| Network Partition | Split-brain handling | Service mesh circuit breaking |

## Author

Haswanth Varma Gangaraju — [GitHub](https://github.com/haswanth-gangaraju)
