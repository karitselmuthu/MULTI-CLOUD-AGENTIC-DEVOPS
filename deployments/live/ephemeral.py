"""Ephemeral Kubernetes namespace provisioning and EOD teardown on shared clusters."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re

from apps.api.contracts import Cloud, RequestCreate
from deployments.live.executor import CommandRunner, default_runner

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class SharedClusterConfig:
    artifacts_dir: Path
    kubectl_bin: str = "kubectl"
    base_domain: str = ""
    aws_context: str = ""
    aws_cluster_name: str = "shared-platform-eks"
    aws_registry_url: str = ""
    aws_storage_class: str = "gp3"
    aws_ingress_class: str = "alb"
    aws_alb_group: str = "shared-platform-alb"
    aws_alb_scheme: str = "internal"
    aws_acm_certificate_arn: str = ""
    gcp_context: str = ""
    gcp_cluster_name: str = "shared-platform-gke"
    gcp_registry_url: str = ""
    gcp_storage_class: str = "standard-rwo"
    gcp_ingress_class: str = "gce-internal"
    gcp_static_ip_name: str = ""
    gcp_tls_secret: str = ""
    pvc_size: str = ""

    @classmethod
    def from_env(cls) -> "SharedClusterConfig":
        return cls(
            artifacts_dir=Path(os.getenv("LIVE_ARTIFACTS_DIR", str(ROOT / ".live-artifacts"))),
            kubectl_bin=os.getenv("KUBECTL_BIN", "kubectl"),
            base_domain=os.getenv("SHARED_BASE_DOMAIN", "").strip().rstrip("."),
            aws_context=os.getenv("SHARED_AWS_KUBE_CONTEXT", ""),
            aws_cluster_name=os.getenv("SHARED_AWS_CLUSTER_NAME", "shared-platform-eks"),
            aws_registry_url=os.getenv("SHARED_AWS_REGISTRY_URL", ""),
            aws_storage_class=os.getenv("SHARED_AWS_STORAGE_CLASS", "gp3"),
            aws_ingress_class=os.getenv("SHARED_AWS_INGRESS_CLASS", "alb"),
            aws_alb_group=os.getenv("SHARED_AWS_ALB_GROUP", "shared-platform-alb"),
            aws_alb_scheme=os.getenv("SHARED_AWS_ALB_SCHEME", "internal"),
            aws_acm_certificate_arn=os.getenv("SHARED_AWS_ACM_CERT_ARN", ""),
            gcp_context=os.getenv("SHARED_GCP_KUBE_CONTEXT", ""),
            gcp_cluster_name=os.getenv("SHARED_GCP_CLUSTER_NAME", "shared-platform-gke"),
            gcp_registry_url=os.getenv("SHARED_GCP_REGISTRY_URL", ""),
            gcp_storage_class=os.getenv("SHARED_GCP_STORAGE_CLASS", "standard-rwo"),
            gcp_ingress_class=os.getenv("SHARED_GCP_INGRESS_CLASS", "gce-internal"),
            gcp_static_ip_name=os.getenv("SHARED_GCP_STATIC_IP_NAME", ""),
            gcp_tls_secret=os.getenv("SHARED_GCP_TLS_SECRET", ""),
            pvc_size=os.getenv("EPHEMERAL_PVC_SIZE", ""),
        )


def ephemeral_namespace_for(request: RequestCreate) -> str:
    raw = f"{request.application.name}-{request.environment.value}"[:63].rstrip("-")
    return re.sub(r"[^a-z0-9-]", "-", raw.lower())


def app_hostname_for(request: RequestCreate, cloud: Cloud, base_domain: str) -> str:
    domain = base_domain.strip().strip(".")
    if not domain:
        return ""
    suffix = f"-{cloud.value}" if request.cloud == Cloud.BOTH else ""
    return f"{request.application.name}{suffix}.{domain}"


def _target_clouds(request: RequestCreate) -> list[Cloud]:
    if request.cloud == Cloud.BOTH:
        return [Cloud.AWS, Cloud.GCP]
    return [request.cloud]


def _kubectl_cmd(config: SharedClusterConfig, cloud: Cloud, *args: str) -> list[str]:
    ctx = config.aws_context if cloud == Cloud.AWS else config.gcp_context
    cmd = [config.kubectl_bin]
    if ctx:
        cmd.extend(["--context", ctx])
    cmd.extend(args)
    return cmd


def _storage_class_for(config: SharedClusterConfig, cloud: Cloud) -> str:
    return config.aws_storage_class if cloud == Cloud.AWS else config.gcp_storage_class


def render_ephemeral_manifests(
    request: RequestCreate,
    namespace: str,
    storage_class: str,
    *,
    pvc_size: str = "",
) -> str:
    """Render Namespace, ServiceAccount, ResourceQuota, NetworkPolicy, and optional PVC."""
    ttl = str(request.ttl_hours or 8)
    app_name = request.application.name
    docs = [
        f"""apiVersion: v1
kind: Namespace
metadata:
  name: {namespace}
  labels:
    app.kubernetes.io/managed-by: multicloud-agentic-devops
    devops.platform/environment: {request.environment.value}
    devops.platform/ttl-hours: "{ttl}"
""",
        f"""apiVersion: v1
kind: ServiceAccount
metadata:
  name: {app_name}
  namespace: {namespace}
""",
        f"""apiVersion: v1
kind: ResourceQuota
metadata:
  name: ephemeral-quota
  namespace: {namespace}
spec:
  hard:
    requests.cpu: "2"
    requests.memory: 4Gi
    limits.cpu: "4"
    limits.memory: 8Gi
    persistentvolumeclaims: "4"
""",
        f"""apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: isolate-ephemeral-namespace
  namespace: {namespace}
spec:
  podSelector: {{}}
  policyTypes: [Ingress, Egress]
  ingress:
    - from:
        - podSelector: {{}}
    - ports:
        - protocol: TCP
          port: 8000
        - protocol: TCP
          port: 8501
  egress:
    - to:
        - podSelector: {{}}
    - ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
        - protocol: TCP
          port: 443
""",
    ]
    if pvc_size:
        docs.append(
            f"""apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {app_name}-data
  namespace: {namespace}
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: {storage_class}
  resources:
    requests:
      storage: {pvc_size}
"""
        )
    return "\n---\n".join(docs)


def plan_ephemeral_app(
    workflow_id: str,
    request: RequestCreate,
    *,
    config: SharedClusterConfig | None = None,
) -> tuple[str, Path]:
    """Render and hash deterministic ephemeral manifests for approval binding."""
    cfg = config or SharedClusterConfig.from_env()
    namespace = ephemeral_namespace_for(request)
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", workflow_id)
    work_dir = cfg.artifacts_dir / safe
    work_dir.mkdir(parents=True, exist_ok=True)

    rendered_by_cloud: dict[str, str] = {}
    for cloud in _target_clouds(request):
        manifest = render_ephemeral_manifests(
            request,
            namespace,
            _storage_class_for(cfg, cloud),
            pvc_size=cfg.pvc_size,
        )
        rendered_by_cloud[cloud.value] = manifest
        (work_dir / f"ephemeral-{cloud.value}.yaml").write_text(manifest)

    canonical = json.dumps(rendered_by_cloud, sort_keys=True, separators=(",", ":"))
    plan_sha256 = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    (work_dir / "ephemeral-manifest.json").write_text(
        json.dumps({"plan_sha256": plan_sha256, "clouds": list(rendered_by_cloud)}, sort_keys=True)
    )
    return plan_sha256, work_dir


def _run_kubectl(runner: CommandRunner, args: list[str], *, stdin_text: str | None = None, label: str) -> None:
    proc = runner(args, cwd=ROOT, stdin_text=stdin_text)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"{label} failed (exit {proc.returncode}): {detail}")


def _outputs_for_cloud(
    cfg: SharedClusterConfig,
    request: RequestCreate,
    cloud: Cloud,
    namespace: str,
    prefix: str,
) -> dict[str, str]:
    hostname = app_hostname_for(request, cloud, cfg.base_domain)
    if cloud == Cloud.AWS:
        raw = {
            "eks_cluster_name": cfg.aws_cluster_name,
            "ecr_repository_url": cfg.aws_registry_url,
            "namespace": namespace,
            "storage_class": cfg.aws_storage_class,
            "ingress_class": cfg.aws_ingress_class,
            "alb_group_name": cfg.aws_alb_group,
            "alb_scheme": cfg.aws_alb_scheme,
            "acm_certificate_arn": cfg.aws_acm_certificate_arn,
            "routing_mode": "subdomain",
            "app_hostname": hostname,
            "app_url": f"https://{hostname}/" if hostname else "",
        }
    else:
        raw = {
            "gke_cluster_name": cfg.gcp_cluster_name,
            "artifact_registry_url": cfg.gcp_registry_url,
            "namespace": namespace,
            "storage_class": cfg.gcp_storage_class,
            "ingress_class": cfg.gcp_ingress_class,
            "global_static_ip_name": cfg.gcp_static_ip_name,
            "tls_secret_name": cfg.gcp_tls_secret,
            "managed_certificate_name": f"{request.application.name}-cert" if hostname and not cfg.gcp_tls_secret else "",
            "routing_mode": "subdomain",
            "app_hostname": hostname,
            "app_url": f"https://{hostname}/" if hostname else "",
        }
    return {(f"{prefix}{k}" if prefix else k): v for k, v in raw.items() if v}


def provision_ephemeral_app(
    workflow_id: str,
    request: RequestCreate,
    expected_plan_sha256: str,
    *,
    config: SharedClusterConfig | None = None,
    runner: CommandRunner = default_runner,
) -> dict[str, str]:
    """Verify the approved ephemeral manifest hash, apply per-app K8s resources, and return outputs."""
    cfg = config or SharedClusterConfig.from_env()
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", workflow_id)
    work_dir = cfg.artifacts_dir / safe
    meta_path = work_dir / "ephemeral-manifest.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"ephemeral manifest metadata not found at {meta_path}")

    clouds = _target_clouds(request)
    rendered_by_cloud: dict[str, str] = {}
    for cloud in clouds:
        yaml_path = work_dir / f"ephemeral-{cloud.value}.yaml"
        if not yaml_path.is_file():
            raise FileNotFoundError(f"ephemeral manifest not found at {yaml_path}")
        rendered_by_cloud[cloud.value] = yaml_path.read_text()

    actual_sha = hashlib.sha256(
        json.dumps(rendered_by_cloud, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if actual_sha != expected_plan_sha256:
        raise PermissionError("ephemeral manifest digest does not match approved plan_digest")

    namespace = ephemeral_namespace_for(request)
    outputs: dict[str, str] = {"ttl_hours": str(request.ttl_hours or 8)}
    for cloud in clouds:
        _run_kubectl(
            runner,
            _kubectl_cmd(cfg, cloud, "apply", "-f", "-"),
            stdin_text=rendered_by_cloud[cloud.value],
            label=f"kubectl apply ({cloud.value})",
        )
        prefix = f"{cloud.value}_" if len(clouds) > 1 else ""
        outputs.update(_outputs_for_cloud(cfg, request, cloud, namespace, prefix))

    (work_dir / "outputs.json").write_text(json.dumps(outputs, sort_keys=True))
    return outputs


def teardown_ephemeral_app(
    workflow_id: str,
    request: RequestCreate,
    *,
    config: SharedClusterConfig | None = None,
    runner: CommandRunner = default_runner,
) -> dict[str, str]:
    """Delete ephemeral Kubernetes namespaces at EOD while keeping shared clusters and registries intact."""
    cfg = config or SharedClusterConfig.from_env()
    namespace = ephemeral_namespace_for(request)
    deleted: list[str] = []
    for cloud in _target_clouds(request):
        _run_kubectl(
            runner,
            _kubectl_cmd(cfg, cloud, "delete", "namespace", namespace, "--ignore-not-found=true", "--wait=true"),
            label=f"kubectl delete namespace ({cloud.value})",
        )
        deleted.append(f"{cloud.value}:{namespace}")
    return {"status": "destroyed", "deleted_namespaces": ",".join(deleted)}
