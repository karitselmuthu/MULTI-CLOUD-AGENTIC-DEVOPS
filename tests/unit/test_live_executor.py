import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from agents.shared.tools import MockModuleCatalog
from apps.api.contracts import Cloud, RequestCreate
from deployments.live.executor import (
    LiveExecutionConfig,
    apply_infrastructure,
    deploy_application,
    execution_mode,
    plan_infrastructure,
    terraform_root_for,
)


def _sample_request(cloud: str = "aws", region: str = "us-east-1", module: str = "managed-app") -> RequestCreate:
    return RequestCreate.model_validate({
        "cloud": cloud,
        "environment": "sandbox",
        "requester": "engineer@example.com",
        "cost_center": "cc-platform",
        "application": {"name": "orders-api", "repository": "https://github.com/example/orders-api"},
        "infrastructure": {"region": region, "module": module},
        "approval": {"required": True, "change_record": "CR-42"},
    })


def test_execution_mode_defaults_to_mock(monkeypatch):
    monkeypatch.delenv("EXECUTION_MODE", raising=False)
    assert execution_mode() == "mock"
    monkeypatch.setenv("EXECUTION_MODE", "live")
    assert execution_mode() == "live"


def test_module_catalog_and_roots():
    catalog = MockModuleCatalog()
    assert catalog.supports(Cloud.AWS, "managed-app")
    assert catalog.supports(Cloud.GCP, "managed-app")
    assert catalog.supports(Cloud.AWS, "sandbox-api")
    assert terraform_root_for(Cloud.AWS, "managed-app").name == "aws-app-sandbox"
    assert terraform_root_for(Cloud.GCP, "managed-app").name == "gcp-app-sandbox"


def test_plan_and_apply_bind_exact_binary_plan_digest(tmp_path: Path):
    req = _sample_request("aws", "us-east-1", "managed-app")
    cfg = LiveExecutionConfig(
        artifacts_dir=tmp_path / "artifacts",
        state_bucket="tf-state-bucket",
        aws_account_id="123456789012",
        image_ref="123456789012.dkr.ecr.us-east-1.amazonaws.com/orders@sha256:" + ("a" * 64),
    )
    calls: list[list[str]] = []

    def fake_runner(args: list[str], *, cwd=None, stdin_text=None) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        if args[0] == "terraform" and args[1] == "plan":
            out_arg = next(a for a in args if a.startswith("-out="))
            Path(out_arg.split("=", 1)[1]).write_bytes(b"binary-tfplan-v1")
            return subprocess.CompletedProcess(args, 0, stdout="Plan: 12 to add.", stderr="")
        if args[0] == "terraform" and args[1] == "show":
            return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"resource_changes": []}), stderr="")
        if args[0] == "opa":
            return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"result": [{"expressions": [{"value": []}]}]}), stderr="")
        if args[0] == "terraform" and args[1] == "output":
            return subprocess.CompletedProcess(
                args,
                0,
                stdout=json.dumps({"eks_cluster_name": {"value": "orders-eks"}, "rds_endpoint": {"value": "pg.internal:5432"}}),
                stderr="",
            )
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    artifact = plan_infrastructure("wf-1", req, config=cfg, runner=fake_runner)
    expected_sha = hashlib.sha256(b"binary-tfplan-v1").hexdigest()
    assert artifact.plan_sha256 == expected_sha
    assert artifact.plan_path.is_file()

    with pytest.raises(PermissionError, match="does not match approved plan_digest"):
        apply_infrastructure("wf-1", req, "f" * 64, config=cfg, runner=fake_runner)

    outputs = apply_infrastructure("wf-1", req, expected_sha, config=cfg, runner=fake_runner)
    assert outputs["eks_cluster_name"] == "orders-eks"
    assert outputs["rds_endpoint"] == "pg.internal:5432"
    assert any(cmd[:2] == ["terraform", "apply"] for cmd in calls)


def test_plan_fails_closed_on_opa_deny(tmp_path: Path):
    req = _sample_request("gcp", "us-central1", "managed-app")
    cfg = LiveExecutionConfig(
        artifacts_dir=tmp_path / "artifacts",
        state_bucket="gcp-tf-state",
        gcp_project_id="sandbox-proj-1",
    )

    def denying_runner(args: list[str], *, cwd=None, stdin_text=None) -> subprocess.CompletedProcess[str]:
        if args[0] == "terraform" and args[1] == "plan":
            out_arg = next(a for a in args if a.startswith("-out="))
            Path(out_arg.split("=", 1)[1]).write_bytes(b"bad-plan")
        if args[0] == "terraform" and args[1] == "show":
            return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"resource_changes": []}), stderr="")
        if args[0] == "opa":
            return subprocess.CompletedProcess(
                args, 0,
                stdout=json.dumps({"result": [{"expressions": [{"value": ["public Cloud SQL blocked"]}]}]}),
                stderr="",
            )
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    with pytest.raises(PermissionError, match="public Cloud SQL blocked"):
        plan_infrastructure("wf-2", req, config=cfg, runner=denying_runner)


def test_deploy_application_runs_helm_and_argocd(tmp_path: Path):
    req = _sample_request("gcp", "us-central1", "managed-app")
    digest = "b" * 64
    cfg = LiveExecutionConfig(
        artifacts_dir=tmp_path,
        image_ref=f"us-central1-docker.pkg.dev/proj/app/orders@sha256:{digest}",
        argocd_app="fastapi-service-sandbox",
    )
    calls: list[list[str]] = []

    def fake_runner(args: list[str], *, cwd=None, stdin_text=None) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, stdout="ok", stderr="")

    report = deploy_application(
        "wf-3",
        req,
        digest,
        {"cloudsql_connection_name": "proj:us-central1:orders-pg"},
        config=cfg,
        runner=fake_runner,
    )
    assert report.deployment_status == "healthy"
    assert report.image_ref == cfg.image_ref
    assert any(cmd[0] == "helm" and "database.connectionName=proj:us-central1:orders-pg" in cmd for cmd in calls)
    assert any(cmd == ["argocd", "app", "sync", "fastapi-service-sandbox"] for cmd in calls)


def test_both_clouds_infra_only_handoff_without_image_ref(tmp_path: Path):
    req = RequestCreate.model_validate({
        "cloud": "both",
        "environment": "sandbox",
        "requester": "engineer@example.com",
        "cost_center": "cc-platform",
        "application": {"name": "orders-api", "repository": "https://github.com/example/orders-api"},
        "infrastructure": {"region": "us-east-1", "secondary_region": "us-central1", "module": "managed-app"},
        "approval": {"required": True, "change_record": "CR-99"},
    })
    cfg = LiveExecutionConfig(
        artifacts_dir=tmp_path / "artifacts",
        state_bucket="tf-state-bucket",
        aws_account_id="123456789012",
        gcp_project_id="sandbox-proj-1",
    )

    def fake_runner(args: list[str], *, cwd=None, stdin_text=None) -> subprocess.CompletedProcess[str]:
        if args[0] == "terraform" and args[1] == "plan":
            out_arg = next(a for a in args if a.startswith("-out="))
            Path(out_arg.split("=", 1)[1]).write_bytes(f"plan-{cwd.name}".encode())
            return subprocess.CompletedProcess(args, 0, stdout="ok", stderr="")
        if args[0] == "terraform" and args[1] == "show":
            return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"resource_changes": []}), stderr="")
        if args[0] == "opa":
            return subprocess.CompletedProcess(args, 0, stdout=json.dumps({"result": [{"expressions": [{"value": []}]}]}), stderr="")
        if args[0] == "terraform" and args[1] == "output":
            if cwd.name == "aws-app-sandbox":
                out = {"ecr_repository_url": {"value": "123456789012.dkr.ecr.us-east-1.amazonaws.com/orders-sandbox-app"}, "eks_cluster_name": {"value": "orders-sandbox-eks"}}
            else:
                out = {"artifact_registry_url": {"value": "us-central1-docker.pkg.dev/sandbox-proj-1/orders-sandbox-app"}, "gke_cluster_name": {"value": "orders-sandbox-gke"}}
            return subprocess.CompletedProcess(args, 0, stdout=json.dumps(out), stderr="")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    artifact = plan_infrastructure("wf-both", req, config=cfg, runner=fake_runner)
    outputs = apply_infrastructure("wf-both", req, artifact.plan_sha256, config=cfg, runner=fake_runner)
    assert outputs["aws_eks_cluster_name"] == "orders-sandbox-eks"
    assert outputs["gcp_gke_cluster_name"] == "orders-sandbox-gke"

    report = deploy_application("wf-both", req, artifact.plan_sha256, outputs, config=cfg, runner=fake_runner)
    assert report.deployment_status == "infra_ready"
    assert "123456789012.dkr.ecr.us-east-1.amazonaws.com" in report.image_ref
    assert "us-central1-docker.pkg.dev" in report.image_ref
    assert report.outputs == outputs
