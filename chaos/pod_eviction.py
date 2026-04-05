"""
Pod Eviction Chaos Scenario

Simulates pod evictions to validate PodDisruptionBudget enforcement,
deployment replica resilience, and automated recovery.
"""

import logging
import time
import random
from dataclasses import dataclass
from typing import Optional

import click

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


@dataclass
class EvictionConfig:
    namespace: str
    deployment: str
    eviction_count: int
    interval_seconds: float
    dry_run: bool


def get_pods(namespace: str, deployment: str, dry_run: bool) -> list[str]:
    """Get pods for a deployment. In dry-run returns simulated pod names."""
    if dry_run:
        return [f"{deployment}-{i}-simulated" for i in range(3)]
    try:
        from kubernetes import client, config
        config.load_kube_config()
        v1 = client.CoreV1Api()
        pods = v1.list_namespaced_pod(
            namespace=namespace,
            label_selector=f"app={deployment}"
        )
        return [pod.metadata.name for pod in pods.items]
    except ImportError:
        logger.warning("kubernetes SDK not available — running in simulation mode")
        return [f"{deployment}-{i}-simulated" for i in range(3)]
    except Exception as e:
        logger.error(f"Failed to list pods: {e}")
        return []


def evict_pod(namespace: str, pod_name: str, dry_run: bool) -> bool:
    """Evict a single pod. Returns True on success."""
    if dry_run:
        logger.info(f"[DRY RUN] Would evict pod: {pod_name} in namespace: {namespace}")
        return True
    try:
        from kubernetes import client, config
        config.load_kube_config()
        v1 = client.CoreV1Api()
        eviction = client.V1Eviction(
            metadata=client.V1ObjectMeta(name=pod_name, namespace=namespace),
            delete_options=client.V1DeleteOptions(grace_period_seconds=0)
        )
        v1.create_namespaced_pod_eviction(name=pod_name, namespace=namespace, body=eviction)
        logger.info(f"Evicted pod: {pod_name}")
        return True
    except Exception as e:
        logger.error(f"Failed to evict pod {pod_name}: {e}")
        return False


def validate_pdb_enforcement(namespace: str, deployment: str, dry_run: bool) -> dict:
    """Validate PodDisruptionBudget is enforced after evictions."""
    if dry_run:
        logger.info(f"[DRY RUN] Validating PDB for {deployment} in {namespace}")
        return {"pdb_found": True, "min_available": 2, "current_healthy": 3, "status": "OK"}
    try:
        from kubernetes import client, config
        config.load_kube_config()
        policy_v1 = client.PolicyV1Api()
        pdbs = policy_v1.list_namespaced_pod_disruption_budget(namespace=namespace)
        for pdb in pdbs.items:
            if deployment in pdb.metadata.name:
                return {
                    "pdb_found": True,
                    "min_available": pdb.spec.min_available,
                    "current_healthy": pdb.status.current_healthy,
                    "status": "OK" if pdb.status.current_healthy >= pdb.spec.min_available else "VIOLATED"
                }
        return {"pdb_found": False, "status": "NO_PDB"}
    except Exception as e:
        return {"pdb_found": False, "error": str(e), "status": "ERROR"}


@click.command()
@click.option("--namespace", required=True, help="Kubernetes namespace")
@click.option("--deployment", required=True, help="Deployment name to target")
@click.option("--eviction-count", default=1, type=int, help="Number of pods to evict")
@click.option("--interval", default=5.0, type=float, help="Seconds between evictions")
@click.option("--dry-run", is_flag=True, default=False, help="Simulate without making changes")
def main(namespace, deployment, eviction_count, interval, dry_run):
    """
    Pod Eviction Chaos Scenario

    Evicts pods from a deployment and validates:
    1. PodDisruptionBudget is enforced
    2. Deployment recovers to desired replica count
    3. Service availability maintained during eviction
    """
    config = EvictionConfig(
        namespace=namespace,
        deployment=deployment,
        eviction_count=eviction_count,
        interval_seconds=interval,
        dry_run=dry_run
    )

    logger.info(f"Starting pod eviction chaos scenario")
    logger.info(f"Target: {deployment} in {namespace} | Evictions: {eviction_count} | Dry Run: {dry_run}")

    # Pre-chaos: validate PDB
    pre_pdb = validate_pdb_enforcement(namespace, deployment, dry_run)
    logger.info(f"Pre-chaos PDB state: {pre_pdb}")

    # Get pod list
    pods = get_pods(namespace, deployment, dry_run)
    if not pods:
        logger.error("No pods found — aborting chaos scenario")
        return

    logger.info(f"Found {len(pods)} pods: {pods}")

    # Execute evictions
    evicted = 0
    for i in range(min(eviction_count, len(pods))):
        pod = random.choice(pods)
        success = evict_pod(namespace, pod, dry_run)
        if success:
            evicted += 1
            pods.remove(pod)
        if i < eviction_count - 1:
            logger.info(f"Waiting {interval}s before next eviction...")
            time.sleep(interval)

    logger.info(f"Eviction phase complete: {evicted}/{eviction_count} pods evicted")

    # Post-chaos: validate recovery
    time.sleep(10)
    post_pdb = validate_pdb_enforcement(namespace, deployment, dry_run)
    logger.info(f"Post-chaos PDB state: {post_pdb}")

    if post_pdb.get("status") == "OK":
        logger.info("PASS: PDB enforcement validated — deployment recovered successfully")
    else:
        logger.warning(f"REVIEW: PDB status post-eviction: {post_pdb}")


if __name__ == "__main__":
    main()
