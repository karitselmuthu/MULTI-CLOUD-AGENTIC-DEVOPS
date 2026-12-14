package devops.sandbox_plan_test

import data.devops.sandbox_plan.allow

base := {
    "environment": "sandbox",
    "plan_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "approval": {"valid": true, "plan_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
    "plan": {"resource_changes": [{
        "address": "aws_subnet.private",
        "type": "aws_subnet",
        "change": {"actions": ["create"], "after": {
            "map_public_ip_on_launch": false,
            "tags": {"owner": "team", "cost_center": "cc1", "environment": "sandbox"}
        }}
    }]},
}

test_approved_private_plan if {
    allow with input as base
}

test_wrong_digest_denied if {
    not allow with input as object.union(base, {"plan_sha256": "changed"})
}

test_missing_plan_denied if {
    not allow with input as object.remove(base, ["plan"])
}

test_missing_tags_field_denied if {
    plan := {"resource_changes": [{"address": "aws_vpc.bad", "type": "aws_vpc", "change": {"actions": ["create"], "after": {}}}]}
    not allow with input as object.union(base, {"plan": plan})
}

test_prod_denied if {
    not allow with input as object.union(base, {"environment": "prod"})
}

test_unapproved_type_denied if {
    plan := {"resource_changes": [{"address": "aws_iam_user.bad", "type": "aws_iam_user", "change": {"actions": ["create"], "after": {"tags": {"owner": "team", "cost_center": "cc1", "environment": "sandbox"}}}}]}
    not allow with input as object.union(base, {"plan": plan})
}

test_delete_denied if {
    plan := {"resource_changes": [{"address": "aws_subnet.private", "type": "aws_subnet", "change": {"actions": ["delete"], "after": {"map_public_ip_on_launch": false, "tags": {"owner": "team", "cost_center": "cc1", "environment": "sandbox"}}}}]}
    not allow with input as object.union(base, {"plan": plan})
}

test_public_subnet_denied if {
    plan := {"resource_changes": [{"address": "aws_subnet.public", "type": "aws_subnet", "change": {"actions": ["create"], "after": {"map_public_ip_on_launch": true, "tags": {"owner": "team", "cost_center": "cc1", "environment": "sandbox"}}}}]}
    not allow with input as object.union(base, {"plan": plan})
}

test_missing_tags_denied if {
    plan := {"resource_changes": [{"address": "aws_vpc.bad", "type": "aws_vpc", "change": {"actions": ["create"], "after": {"tags": {"environment": "sandbox"}}}}]}
    not allow with input as object.union(base, {"plan": plan})
}

# Commented out for future Azure support:
# test_public_acr_denied if {
#     plan := {"resource_changes": [{"address": "azurerm_container_registry.bad", "type": "azurerm_container_registry", "change": {"actions": ["create"], "after": {"public_network_access_enabled": true, "tags": {"owner": "team", "cost_center": "cc1", "environment": "sandbox"}}}}]}
#     not allow with input as object.union(base, {"plan": plan})
# }

test_approved_gcp_plan if {
    plan := {"resource_changes": [
        {"address": "google_compute_network.sandbox", "type": "google_compute_network", "change": {"actions": ["create"], "after": {"auto_create_subnetworks": false}}},
        {"address": "google_compute_subnetwork.private", "type": "google_compute_subnetwork", "change": {"actions": ["create"], "after": {"private_ip_google_access": true}}},
        {"address": "google_artifact_registry_repository.images", "type": "google_artifact_registry_repository", "change": {"actions": ["create"], "after": {
            "docker_config": [{"immutable_tags": true}],
            "labels": {"owner": "team", "cost_center": "cc1", "environment": "sandbox"}
        }}}
    ]}
    allow with input as object.union(base, {"plan": plan})
}

test_gcp_auto_subnet_network_denied if {
    plan := {"resource_changes": [{"address": "google_compute_network.bad", "type": "google_compute_network", "change": {"actions": ["create"], "after": {"auto_create_subnetworks": true}}}]}
    not allow with input as object.union(base, {"plan": plan})
}

test_gcp_subnetwork_without_private_google_access_denied if {
    plan := {"resource_changes": [{"address": "google_compute_subnetwork.bad", "type": "google_compute_subnetwork", "change": {"actions": ["create"], "after": {"private_ip_google_access": false}}}]}
    not allow with input as object.union(base, {"plan": plan})
}

test_gcp_mutable_artifact_registry_denied if {
    plan := {"resource_changes": [{"address": "google_artifact_registry_repository.bad", "type": "google_artifact_registry_repository", "change": {"actions": ["create"], "after": {
        "docker_config": [{"immutable_tags": false}],
        "labels": {"owner": "team", "cost_center": "cc1", "environment": "sandbox"}
    }}}]}
    not allow with input as object.union(base, {"plan": plan})
}

test_gcp_missing_labels_denied if {
    plan := {"resource_changes": [{"address": "google_artifact_registry_repository.bad", "type": "google_artifact_registry_repository", "change": {"actions": ["create"], "after": {
        "docker_config": [{"immutable_tags": true}],
        "labels": {"environment": "sandbox"}
    }}}]}
    not allow with input as object.union(base, {"plan": plan})
}
