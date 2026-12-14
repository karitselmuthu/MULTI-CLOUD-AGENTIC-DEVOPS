# Rego v1: https://www.openpolicyagent.org/docs/policy-language
# Terraform JSON plan shape: https://developer.hashicorp.com/terraform/internals/json-format#plan-representation
package devops.sandbox_plan

default allow := false

approved_types := {
    "aws_vpc", "aws_subnet", "aws_ecr_repository",
    "google_compute_network", "google_compute_subnetwork",
    "google_artifact_registry_repository",
    # Commented out for future Azure support:
    # "azurerm_resource_group", "azurerm_virtual_network",
    # "azurerm_subnet", "azurerm_container_registry",
}

deny contains "environment must be sandbox" if {
    input.environment != "sandbox"
}

deny contains "plan digest must match approval" if {
    input.approval.plan_sha256 != input.plan_sha256
}

deny contains "plan digest missing" if {
    not input.plan_sha256
}

deny contains "approval missing" if {
    not input.approval.valid
}

deny contains "empty plan" if {
    count(input.plan.resource_changes) == 0
}

deny contains sprintf("unsupported action: %s", [change.address]) if {
    some change in input.plan.resource_changes
    some action in change.change.actions
    not action in {"create", "update", "no-op"}
}

deny contains sprintf("resource type is not approved: %s", [change.type]) if {
    some change in input.plan.resource_changes
    not change.type in approved_types
}

deny contains sprintf("destructive action blocked: %s", [change.address]) if {
    some change in input.plan.resource_changes
    some action in change.change.actions
    action == "delete"
}

deny contains sprintf("public address blocked: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "aws_subnet"
    change.change.after.map_public_ip_on_launch == true
}

# Commented out for future Azure support:
# deny contains sprintf("public registry blocked: %s", [change.address]) if {
#     some change in input.plan.resource_changes
#     change.type == "azurerm_container_registry"
#     change.change.after.public_network_access_enabled != false
# }

deny contains sprintf("auto-created subnetworks blocked: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "google_compute_network"
    change.change.after.auto_create_subnetworks != false
}

deny contains sprintf("private google access required: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "google_compute_subnetwork"
    change.change.after.private_ip_google_access != true
}

deny contains sprintf("immutable tags required: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "google_artifact_registry_repository"
    not gcp_immutable_tags(change.change.after)
}

gcp_immutable_tags(after) if {
    some cfg in object.get(after, "docker_config", [])
    cfg.immutable_tags == true
}

deny contains sprintf("required tags missing: %s", [change.address]) if {
    some change in input.plan.resource_changes
    startswith(change.type, "aws_")
    not valid_tags(object.get(change.change.after, "tags", {}))
}

deny contains sprintf("required labels missing: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "google_artifact_registry_repository"
    not valid_tags(object.get(change.change.after, "labels", {}))
}

# Commented out for future Azure support:
# deny contains sprintf("required tags missing: %s", [change.address]) if {
#     some change in input.plan.resource_changes
#     startswith(change.type, "azurerm_")
#     change.type != "azurerm_subnet"
#     not valid_tags(object.get(change.change.after, "tags", {}))
# }

valid_tags(tags) if {
    is_string(tags.owner)
    tags.owner != ""
    is_string(tags.cost_center)
    tags.cost_center != ""
    tags.environment == "sandbox"
}

allow if {
    input.environment == "sandbox"
    input.approval.valid == true
    is_string(input.plan_sha256)
    regex.match("^[a-f0-9]{64}$", input.plan_sha256)
    input.approval.plan_sha256 == input.plan_sha256
    count(input.plan.resource_changes) > 0
    count(deny) == 0
}
