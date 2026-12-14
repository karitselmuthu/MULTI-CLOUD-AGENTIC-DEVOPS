import pytest

from apps.cli.gcp_preflight import check_project, validate_network


def test_network_requires_zone_inside_selected_region_and_ipv4_subnet():
    validate_network("us-central1", "us-central1-a", "10.72.0.0/24")
    with pytest.raises(ValueError, match="GCP Region"):
        validate_network("not-a-region", "us-central1-a", "10.72.0.0/24")
    with pytest.raises(ValueError, match="Region"):
        validate_network("us-central1", "us-east1-b", "10.72.0.0/24")
    with pytest.raises(ValueError, match="IPv4"):
        validate_network("us-central1", "us-central1-a", "fd00::/64")


def test_project_check_rejects_mismatch_and_inactive_project(monkeypatch):
    with pytest.raises(ValueError, match="project ID"):
        check_project("BAD_ID", "us-central1")
    monkeypatch.setattr("apps.cli.gcp_preflight.gcp_json", lambda *_: {
        "projectId": "other-project-123", "lifecycleState": "ACTIVE",
    })
    with pytest.raises(PermissionError, match="different GCP project"):
        check_project("sandbox-project-123", "us-central1")
    monkeypatch.setattr("apps.cli.gcp_preflight.gcp_json", lambda *_: {
        "projectId": "sandbox-project-123", "lifecycleState": "DELETE_REQUESTED",
    })
    with pytest.raises(PermissionError, match="not ACTIVE"):
        check_project("sandbox-project-123", "us-central1")
