import json
import subprocess
from pathlib import Path

import pytest

from apps.api.contracts import RequestCreate
from deployments.live.ephemeral import (
    SharedClusterConfig,
    ephemeral_namespace_for,
    plan_ephemeral_app,
    provision_ephemeral_app,
    teardown_ephemeral_app,
)


def _ephemeral_request(cloud: str = "both", ttl_hours: int | None = 8) -> RequestCreate:
    return RequestCreate.model_validate({
        "cloud": cloud,
        "environment": "sandbox",
        "requester": "engineer@example.com",
        "cost_center": "cc-platform",
        "ttl_hours": ttl_hours,
        "application": {"name": "investment-calculator", "repository": "https://github.com/example/investment-calculator"},
        "infrastructure": {"region": "us-east-1", "secondary_region": "us-central1", "module": "ephemeral-app"},
        "approval": {"required": True, "change_record": "CR-101"},
    })


def test_ephemeral_plan_provision_and_eod_teardown_both_clouds(tmp_path: Path):
    req = _ephemeral_request("both", ttl_hours=8)
    assert ephemeral_namespace_for(req) == "investment-calculator-sandbox"
    cfg = SharedClusterConfig(
        artifacts_dir=tmp_path / "artifacts",
        base_domain="apps.example.com",
        aws_context="arn:aws:eks:us-east-1:123456789012:cluster/shared-platform-eks",
        aws_cluster_name="shared-platform-eks",
        aws_registry_url="123456789012.dkr.ecr.us-east-1.amazonaws.com/shared-apps",
        aws_alb_scheme="internet-facing",
        aws_acm_certificate_arn="arn:aws:acm:us-east-1:123456789012:certificate/abc-123",
        gcp_context="gke_proj_us-central1_shared-platform-gke",
        gcp_cluster_name="shared-platform-gke",
        gcp_registry_url="us-central1-docker.pkg.dev/proj/shared-apps",
        gcp_ingress_class="gce",
        gcp_static_ip_name="shared-platform-ingress-ip",
        pvc_size="5Gi",
    )

    plan_sha, work_dir = plan_ephemeral_app("wf-eph-1", req, config=cfg)
    assert (work_dir / "ephemeral-aws.yaml").is_file()
    assert (work_dir / "ephemeral-gcp.yaml").is_file()
    assert "storageClassName: gp3" in (work_dir / "ephemeral-aws.yaml").read_text()
    assert "port: 8501" in (work_dir / "ephemeral-aws.yaml").read_text()
    assert "storageClassName: standard-rwo" in (work_dir / "ephemeral-gcp.yaml").read_text()

    calls: list[tuple[list[str], str | None]] = []

    def fake_runner(args: list[str], *, cwd=None, stdin_text=None) -> subprocess.CompletedProcess[str]:
        calls.append((args, stdin_text))
        return subprocess.CompletedProcess(args, 0, stdout="ok", stderr="")

    with pytest.raises(PermissionError, match="does not match approved plan_digest"):
        provision_ephemeral_app("wf-eph-1", req, "0" * 64, config=cfg, runner=fake_runner)

    outputs = provision_ephemeral_app("wf-eph-1", req, plan_sha, config=cfg, runner=fake_runner)
    assert outputs["aws_eks_cluster_name"] == "shared-platform-eks"
    assert outputs["aws_ecr_repository_url"] == "123456789012.dkr.ecr.us-east-1.amazonaws.com/shared-apps"
    assert outputs["aws_app_url"] == "https://investment-calculator-aws.apps.example.com/"
    assert outputs["aws_acm_certificate_arn"] == "arn:aws:acm:us-east-1:123456789012:certificate/abc-123"
    assert outputs["aws_alb_scheme"] == "internet-facing"
    assert outputs["gcp_gke_cluster_name"] == "shared-platform-gke"
    assert outputs["gcp_artifact_registry_url"] == "us-central1-docker.pkg.dev/proj/shared-apps"
    assert outputs["gcp_app_url"] == "https://investment-calculator-gcp.apps.example.com/"
    assert outputs["gcp_global_static_ip_name"] == "shared-platform-ingress-ip"
    assert outputs["gcp_managed_certificate_name"] == "investment-calculator-cert"
    assert outputs["ttl_hours"] == "8"
    assert sum(1 for args, _ in calls if "apply" in args) == 2

    teardown_result = teardown_ephemeral_app("wf-eph-1", req, config=cfg, runner=fake_runner)
    assert teardown_result["status"] == "destroyed"
    assert "aws:investment-calculator-sandbox" in teardown_result["deleted_namespaces"]
    assert "gcp:investment-calculator-sandbox" in teardown_result["deleted_namespaces"]
    assert sum(1 for args, _ in calls if "delete" in args and "namespace" in args) == 2
