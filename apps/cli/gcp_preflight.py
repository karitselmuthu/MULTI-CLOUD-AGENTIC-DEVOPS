"""Read-only project and network checks before a GCP sandbox plan.

Sources: https://cloud.google.com/sdk/gcloud/reference/projects/describe
         https://cloud.google.com/sdk/gcloud/reference/compute/zones/describe
"""

import argparse
import ipaddress
import json
import re
import subprocess


def validate_network(region: str, zone: str, subnet_cidr: str) -> None:
    if not re.fullmatch(r"[a-z]+-[a-z]+[0-9]+", region):
        raise ValueError("invalid GCP Region")
    if not re.fullmatch(re.escape(region) + r"-[a-z]", zone):
        raise ValueError("zone must belong to the chosen Region")
    subnet = ipaddress.ip_network(subnet_cidr, strict=True)
    if subnet.version != 4:
        raise ValueError("private subnet must be IPv4")


def gcp_json(project_id: str, operation: list[str]) -> dict | list:
    result = subprocess.run(
        ["gcloud", *operation, "--project", project_id, "--format", "json", "--quiet"],
        check=False, capture_output=True, text=True, timeout=20,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "GCP read-only call failed")
    return json.loads(result.stdout)


def check_project(project_id: str, region: str) -> dict:
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project_id):
        raise ValueError("approved GCP project ID is required (6-30 lowercase letters, digits, or hyphens)")
    project = gcp_json(project_id, ["projects", "describe", project_id])
    if not isinstance(project, dict) or project.get("projectId") != project_id:
        raise PermissionError("gcloud resolved to a different GCP project")
    if project.get("lifecycleState") != "ACTIVE":
        raise PermissionError("GCP project is not ACTIVE")
    return project


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only GCP sandbox project and network preflight")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--zone", required=True)
    parser.add_argument("--subnet-cidr", required=True)
    args = parser.parse_args()
    try:
        validate_network(args.region, args.zone, args.subnet_cidr)
        project = check_project(args.project_id, args.region)
        zone_info = gcp_json(args.project_id, ["compute", "zones", "describe", args.zone])
        if not isinstance(zone_info, dict) or zone_info.get("status") != "UP":
            raise ValueError("GCP zone is not UP for this project")
    except (ValueError, PermissionError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
    print(f"Verified GCP project {project['projectId']} ({project.get('projectNumber', 'unknown')}) in {args.region}.")


if __name__ == "__main__":
    main()
