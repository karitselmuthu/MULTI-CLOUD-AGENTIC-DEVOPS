# Rego v1: https://www.openpolicyagent.org/docs/policy-language
# Terraform JSON plan shape: https://developer.hashicorp.com/terraform/internals/json-format#plan-representation
package devops.sandbox_plan

default allow := false

approved_types := {
    "aws_vpc", "aws_subnet", "aws_ecr_repository",
    "aws_internet_gateway", "aws_route_table", "aws_route_table_association",
    "aws_acm_certificate", "aws_acm_certificate_validation", "aws_route53_record",
    "aws_kms_key", "aws_cloudwatch_log_group", "aws_iam_role",
    "aws_iam_role_policy", "aws_iam_role_policy_attachment", "aws_flow_log",
    "aws_security_group", "aws_vpc_security_group_ingress_rule", "aws_vpc_security_group_egress_rule",
    "aws_eks_cluster", "aws_eks_node_group", "aws_eks_addon",
    "aws_iam_openid_connect_provider",
    "aws_db_subnet_group", "aws_db_parameter_group", "aws_db_instance",
    "google_compute_network", "google_compute_subnetwork",
    "google_compute_global_address", "google_service_networking_connection",
    "google_compute_router", "google_compute_router_nat", "google_dns_record_set",
    "google_artifact_registry_repository",
    "google_container_cluster", "google_sql_database_instance", "google_sql_database",
    "google_service_account", "google_project_iam_member", "google_artifact_registry_repository_iam_member",
    # Commented out for future Azure support:
    # "azurerm_resource_group", "azurerm_virtual_network",
    # "azurerm_subnet", "azurerm_container_registry",
}

non_taggable_aws_types := {
    "aws_iam_role_policy",
    "aws_iam_role_policy_attachment",
    "aws_route_table_association",
    "aws_acm_certificate_validation",
    "aws_route53_record",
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
    not authorized_delete(action)
}

authorized_delete(action) if {
    action == "delete"
    teardown_authorized
}

deny contains sprintf("resource type is not approved: %s", [change.type]) if {
    some change in input.plan.resource_changes
    not change.type in approved_types
}

deny contains sprintf("destructive action blocked: %s", [change.address]) if {
    some change in input.plan.resource_changes
    some action in change.change.actions
    action == "delete"
    not teardown_authorized
}

teardown_authorized if {
    input.teardown == true
    input.environment == "sandbox"
    input.approval.valid == true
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
    not change.type in non_taggable_aws_types
    not valid_tags(object.get(change.change.after, "tags", {}))
}

deny contains sprintf("public EKS endpoint blocked: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "aws_eks_cluster"
    some cfg in object.get(change.change.after, "vpc_config", [])
    cfg.endpoint_public_access != false
}

deny contains sprintf("EKS secrets encryption required: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "aws_eks_cluster"
    count(object.get(change.change.after, "encryption_config", [])) == 0
}

deny contains sprintf("public RDS instance blocked: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "aws_db_instance"
    change.change.after.publicly_accessible != false
}

deny contains sprintf("RDS storage encryption required: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "aws_db_instance"
    change.change.after.storage_encrypted != true
}

deny contains sprintf("GKE Autopilot private cluster required: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "google_container_cluster"
    not gke_private_autopilot(change.change.after)
}

gke_private_autopilot(after) if {
    after.enable_autopilot == true
    some cfg in object.get(after, "private_cluster_config", [])
    cfg.enable_private_nodes == true
    cfg.enable_private_endpoint == true
}

deny contains sprintf("public Cloud SQL blocked: %s", [change.address]) if {
    some change in input.plan.resource_changes
    change.type == "google_sql_database_instance"
    not cloudsql_private_encrypted(change.change.after)
}

cloudsql_private_encrypted(after) if {
    some settings in object.get(after, "settings", [])
    some ip in object.get(settings, "ip_configuration", [])
    ip.ipv4_enabled == false
    ip.ssl_mode == "ENCRYPTED_ONLY"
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
