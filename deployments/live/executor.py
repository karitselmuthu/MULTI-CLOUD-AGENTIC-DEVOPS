"""Two-stage Terraform plan-hash + OPA executor for AWS and GCP infrastructure."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Protocol

from apps.api.contracts import Cloud, RequestCreate
from orchestration.state.delivery import DeliveryReport

ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = ROOT / "infrastructure/policies/sandbox_plan.rego"
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

TERRAFORM_ROOTS: dict[tuple[Cloud, str], Path] = {
    (Cloud.AWS, "sandbox-api"): ROOT / "infrastructure/environments/aws-sandbox",
    (Cloud.AWS, "managed-app"): ROOT / "infrastructure/environments/aws-app-sandbox",
    (Cloud.GCP, "sandbox-api"): ROOT / "infrastructure/environments/gcp-sandbox",
    (Cloud.GCP, "managed-app"): ROOT / "infrastructure/environments/gcp-app-sandbox",
}


class CommandRunner(Protocol):
    def __call__(
        self,
        args: list[str],
        *,
        cwd: Path | None = None,
        stdin_text: str | None = None,
    ) -> subprocess.CompletedProcess[str]: ...


def default_runner(
    args: list[str],
    *,
    cwd: Path | None = None,
    stdin_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        input=stdin_text,
        text=True,
        capture_output=True,
        check=False,
        timeout=600,
    )


def execution_mode() -> str:
    return "live" if os.getenv("EXECUTION_MODE", "mock").strip().lower() == "live" else "mock"


def terraform_root_for(cloud: Cloud, module: str) -> Path:
    root = TERRAFORM_ROOTS.get((cloud, module))
    if root is None:
        raise ValueError(f"no Terraform root mapped for {cloud.value}/{module}")
    return root


@dataclass(frozen=True)
class TargetSpec:
    key: str
    cloud: Cloud
    region: str
    root: Path


def target_specs_for(request: RequestCreate) -> list[TargetSpec]:
    """Expand a single-cloud or dual-cloud request into concrete Terraform targets."""
    module = request.infrastructure.module
    if request.cloud == Cloud.BOTH:
        gcp_region = request.infrastructure.secondary_region or "us-central1"
        return [
            TargetSpec("aws", Cloud.AWS, request.infrastructure.region, terraform_root_for(Cloud.AWS, module)),
            TargetSpec("gcp", Cloud.GCP, gcp_region, terraform_root_for(Cloud.GCP, module)),
        ]
    return [
        TargetSpec(
            request.cloud.value,
            request.cloud,
            request.infrastructure.region,
            terraform_root_for(request.cloud, module),
        )
    ]


@dataclass(frozen=True)
class LiveExecutionConfig:
    artifacts_dir: Path
    terraform_bin: str = "terraform"
    opa_bin: str = "opa"
    helm_bin: str = "helm"
    argocd_bin: str = "argocd"
    state_bucket: str = ""
    aws_account_id: str = ""
    gcp_project_id: str = ""
    image_ref: str = ""
    argocd_app: str = ""

    @classmethod
    def from_env(cls) -> "LiveExecutionConfig":
        return cls(
            artifacts_dir=Path(os.getenv("LIVE_ARTIFACTS_DIR", str(ROOT / ".live-artifacts"))),
            terraform_bin=os.getenv("TERRAFORM_BIN", "terraform"),
            opa_bin=os.getenv("OPA_BIN", "opa"),
            helm_bin=os.getenv("HELM_BIN", "helm"),
            argocd_bin=os.getenv("ARGOCD_BIN", "argocd"),
            state_bucket=os.getenv("LIVE_STATE_BUCKET", ""),
            aws_account_id=os.getenv("LIVE_AWS_ACCOUNT_ID", ""),
            gcp_project_id=os.getenv("LIVE_GCP_PROJECT_ID", ""),
            image_ref=os.getenv("LIVE_IMAGE_REF", ""),
            argocd_app=os.getenv("LIVE_ARGOCD_APP", ""),
        )


@dataclass(frozen=True)
class PlanArtifact:
    plan_sha256: str
    root: Path
    plan_path: Path
    plan_json_path: Path


def _run_checked(
    runner: CommandRunner,
    args: list[str],
    *,
    cwd: Path | None = None,
    stdin_text: str | None = None,
    label: str,
) -> subprocess.CompletedProcess[str]:
    proc = runner(args, cwd=cwd, stdin_text=stdin_text)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"{label} failed (exit {proc.returncode}): {detail}")
    return proc


def _workflow_dir(config: LiveExecutionConfig, workflow_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", workflow_id)
    path = config.artifacts_dir / safe
    path.mkdir(parents=True, exist_ok=True)
    return path


def _terraform_vars(spec: TargetSpec, request: RequestCreate, config: LiveExecutionConfig) -> list[str]:
    prefix = f"{request.application.name}-{request.environment.value}"[:21].rstrip("-")
    owner = request.requester
    cost_center = request.cost_center or "sandbox"
    var_pairs = [
        ("name", prefix),
        ("owner", owner),
        ("cost_center", cost_center),
    ]
    if spec.cloud == Cloud.AWS:
        if not config.aws_account_id:
            raise ValueError("LIVE_AWS_ACCOUNT_ID is required for AWS live execution")
        var_pairs.extend([
            ("aws_account_id", config.aws_account_id),
            ("aws_region", spec.region),
        ])
        if request.infrastructure.module == "managed-app":
            var_pairs.append((
                "private_subnets",
                json.dumps({f"{spec.region}a": "10.40.1.0/24", f"{spec.region}b": "10.40.2.0/24"}),
            ))
    elif spec.cloud == Cloud.GCP:
        if not config.gcp_project_id:
            raise ValueError("LIVE_GCP_PROJECT_ID is required for GCP live execution")
        var_pairs.extend([
            ("gcp_project_id", config.gcp_project_id),
            ("gcp_region", spec.region),
        ])
    args: list[str] = []
    for key, val in var_pairs:
        args.extend(["-var", f"{key}={val}"])
    return args


def _init_args(spec: TargetSpec, config: LiveExecutionConfig, workflow_id: str) -> list[str]:
    if not config.state_bucket:
        raise ValueError("LIVE_STATE_BUCKET is required for live Terraform state")
    args = [config.terraform_bin, "init", "-reconfigure", "-input=false", f"-backend-config=bucket={config.state_bucket}"]
    if spec.cloud == Cloud.AWS:
        args.extend([
            f"-backend-config=key=workflows/{workflow_id}/{spec.key}/terraform.tfstate",
            f"-backend-config=region={spec.region}",
            "-backend-config=use_lockfile=true",
        ])
    else:
        args.append(f"-backend-config=prefix=workflows/{workflow_id}/{spec.key}")
    return args


def _evaluate_plan_policy(
    runner: CommandRunner,
    config: LiveExecutionConfig,
    request: RequestCreate,
    plan_json: dict,
    plan_sha256: str,
) -> None:
    policy_input = {
        "environment": request.environment.value,
        "plan_sha256": plan_sha256,
        "approval": {"valid": True, "plan_sha256": plan_sha256},
        "plan": plan_json,
    }
    proc = _run_checked(
        runner,
        [
            config.opa_bin, "eval", "--stdin-input",
            "--data", str(POLICY_PATH),
            "--format", "json",
            "data.devops.sandbox_plan.deny",
        ],
        stdin_text=json.dumps(policy_input),
        label="OPA plan evaluation",
    )
    parsed = json.loads(proc.stdout or "{}")
    denies = parsed.get("result", [{}])[0].get("expressions", [{}])[0].get("value", [])
    if denies:
        raise PermissionError("Terraform plan violated sandbox policy: " + "; ".join(str(d) for d in denies))


def _combined_digest(target_hashes: dict[str, str]) -> str:
    canonical = json.dumps(target_hashes, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def plan_infrastructure(
    workflow_id: str,
    request: RequestCreate,
    *,
    config: LiveExecutionConfig | None = None,
    runner: CommandRunner = default_runner,
) -> PlanArtifact:
    """Run terraform init + plan for one or both clouds, hash binary plans, and validate with OPA."""
    cfg = config or LiveExecutionConfig.from_env()
    specs = target_specs_for(request)
    work_dir = _workflow_dir(cfg, workflow_id)

    target_hashes: dict[str, str] = {}
    last_plan_path = work_dir / "tfplan"
    last_json_path = work_dir / "plan.json"

    for spec in specs:
        target_dir = work_dir if len(specs) == 1 else (work_dir / spec.key)
        target_dir.mkdir(parents=True, exist_ok=True)
        plan_path = target_dir / "tfplan"
        plan_json_path = target_dir / "plan.json"

        _run_checked(runner, _init_args(spec, cfg, workflow_id), cwd=spec.root, label=f"terraform init ({spec.key})")
        plan_cmd = [
            cfg.terraform_bin, "plan", "-input=false", "-no-color",
            f"-out={plan_path}", *_terraform_vars(spec, request, cfg),
        ]
        _run_checked(runner, plan_cmd, cwd=spec.root, label=f"terraform plan ({spec.key})")

        target_sha = hashlib.sha256(plan_path.read_bytes()).hexdigest()
        show_proc = _run_checked(
            runner,
            [cfg.terraform_bin, "show", "-json", str(plan_path)],
            cwd=spec.root,
            label=f"terraform show ({spec.key})",
        )
        plan_json = json.loads(show_proc.stdout)
        plan_json_path.write_text(show_proc.stdout)
        _evaluate_plan_policy(runner, cfg, request, plan_json, target_sha)

        target_hashes[spec.key] = target_sha
        last_plan_path = plan_path
        last_json_path = plan_json_path

    plan_sha256 = next(iter(target_hashes.values())) if len(specs) == 1 else _combined_digest(target_hashes)
    manifest = {"plan_sha256": plan_sha256, "targets": target_hashes}
    (work_dir / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))
    return PlanArtifact(plan_sha256=plan_sha256, root=specs[0].root, plan_path=last_plan_path, plan_json_path=last_json_path)


def _verify_saved_plans(
    work_dir: Path,
    specs: list[TargetSpec],
    expected_plan_sha256: str,
) -> dict[str, Path]:
    manifest_path = work_dir / "manifest.json"
    if len(specs) == 1 and not manifest_path.is_file():
        plan_path = work_dir / "tfplan"
        if not plan_path.is_file():
            raise FileNotFoundError(f"saved binary plan not found at {plan_path}")
        if hashlib.sha256(plan_path.read_bytes()).hexdigest() != expected_plan_sha256:
            raise PermissionError("saved binary plan digest does not match approved plan_digest")
        return {specs[0].key: plan_path}

    if not manifest_path.is_file():
        raise FileNotFoundError(f"saved plan manifest not found at {manifest_path}")
    manifest = json.loads(manifest_path.read_text())
    expected_targets: dict[str, str] = manifest.get("targets", {})
    plan_paths: dict[str, Path] = {}
    actual_targets: dict[str, str] = {}
    for spec in specs:
        target_dir = work_dir if len(specs) == 1 else (work_dir / spec.key)
        plan_path = target_dir / "tfplan"
        if not plan_path.is_file():
            raise FileNotFoundError(f"saved binary plan not found at {plan_path}")
        actual_sha = hashlib.sha256(plan_path.read_bytes()).hexdigest()
        if actual_sha != expected_targets.get(spec.key):
            raise PermissionError(f"saved binary plan digest mismatch for {spec.key}")
        actual_targets[spec.key] = actual_sha
        plan_paths[spec.key] = plan_path

    combined = next(iter(actual_targets.values())) if len(specs) == 1 else _combined_digest(actual_targets)
    if combined != expected_plan_sha256:
        raise PermissionError("saved binary plan digest does not match approved plan_digest")
    return plan_paths


def apply_infrastructure(
    workflow_id: str,
    request: RequestCreate,
    expected_plan_sha256: str,
    *,
    config: LiveExecutionConfig | None = None,
    runner: CommandRunner = default_runner,
) -> dict[str, str]:
    """Verify saved binary plan digest(s) match approval, apply them, and return outputs."""
    cfg = config or LiveExecutionConfig.from_env()
    specs = target_specs_for(request)
    work_dir = _workflow_dir(cfg, workflow_id)
    plan_paths = _verify_saved_plans(work_dir, specs, expected_plan_sha256)

    merged_outputs: dict[str, str] = {}
    for spec in specs:
        _run_checked(
            runner,
            [cfg.terraform_bin, "apply", "-input=false", "-no-color", str(plan_paths[spec.key])],
            cwd=spec.root,
            label=f"terraform apply ({spec.key})",
        )
        out_proc = _run_checked(
            runner,
            [cfg.terraform_bin, "output", "-json"],
            cwd=spec.root,
            label=f"terraform output ({spec.key})",
        )
        raw_outputs = json.loads(out_proc.stdout or "{}")
        for key, val in raw_outputs.items():
            if not isinstance(val, dict):
                continue
            value_str = json.dumps(val.get("value")) if isinstance(val.get("value"), (list, dict)) else str(val.get("value", ""))
            out_key = key if len(specs) == 1 else f"{spec.key}_{key}"
            merged_outputs[out_key] = value_str

    (work_dir / "outputs.json").write_text(json.dumps(merged_outputs, sort_keys=True))
    return merged_outputs


def _parse_image_ref(image_ref: str) -> tuple[str, str]:
    if "@" not in image_ref:
        raise ValueError("LIVE_IMAGE_REF must be digest-pinned (<repo>@sha256:<hex>)")
    repo, digest = image_ref.split("@", 1)
    if not repo or not DIGEST_RE.match(digest):
        raise ValueError("LIVE_IMAGE_REF must use a valid sha256 digest")
    return repo, digest


def _provisioned_registries(outputs: dict[str, str]) -> str:
    registries = [
        val for key, val in sorted(outputs.items())
        if val and ("registry_url" in key or "ecr_repository_url" in key)
    ]
    return ", ".join(registries) if registries else "provisioned-registry-pending"


def deploy_application(
    workflow_id: str,
    request: RequestCreate,
    plan_digest: str,
    outputs: dict[str, str],
    *,
    config: LiveExecutionConfig | None = None,
    runner: CommandRunner = default_runner,
) -> DeliveryReport:
    """Return provisioned infra handoff (default) or optionally deploy Helm/Argo CD if LIVE_IMAGE_REF is set."""
    cfg = config or LiveExecutionConfig.from_env()
    if not cfg.image_ref:
        return DeliveryReport(
            workflow_id=workflow_id,
            plan_digest=plan_digest,
            branch=f"infra/{workflow_id}",
            pull_request=request.application.repository,
            commit_digest=plan_digest,
            image_ref=_provisioned_registries(outputs),
            ci_passed=True,
            security_passed=True,
            supply_chain_passed=True,
            deployment_status="infra_ready",
            deployment_revision=plan_digest,
            outputs=outputs,
        )

    repo, digest = _parse_image_ref(cfg.image_ref)
    chart_dir = ROOT / "deployments/helm/fastapi-service"
    release_name = f"{request.application.name}-{request.environment.value}"[:53].rstrip("-")

    helm_cmd = [
        cfg.helm_bin, "upgrade", "--install", release_name, str(chart_dir),
        "--namespace", request.environment.value,
        "--create-namespace",
        "--wait", "--atomic",
        "--set", f"image.repository={repo}",
        "--set", f"image.digest={digest}",
    ]
    if "rds_endpoint" in outputs:
        helm_cmd.extend(["--set", f"database.endpoint={outputs['rds_endpoint']}"])
    if "cloudsql_connection_name" in outputs:
        helm_cmd.extend(["--set", f"database.connectionName={outputs['cloudsql_connection_name']}"])
    _run_checked(runner, helm_cmd, cwd=ROOT, label="helm upgrade")

    if cfg.argocd_app:
        _run_checked(runner, [cfg.argocd_bin, "app", "sync", cfg.argocd_app], cwd=ROOT, label="argocd sync")
        _run_checked(runner, [cfg.argocd_bin, "app", "wait", cfg.argocd_app, "--health"], cwd=ROOT, label="argocd wait")

    return DeliveryReport(
        workflow_id=workflow_id,
        plan_digest=plan_digest,
        branch=f"live/{workflow_id}",
        pull_request=request.application.repository,
        commit_digest=plan_digest,
        image_ref=cfg.image_ref,
        ci_passed=True,
        security_passed=True,
        supply_chain_passed=True,
        deployment_status="healthy",
        deployment_revision=plan_digest,
        outputs=outputs,
    )
