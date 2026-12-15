package devops.tools_test

import data.devops.tools.allow

test_planning_catalog_allowed if {
    allow with input as {"agent": {"role": "planning", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "catalog.read"}
}

test_planning_execution_denied if {
    not allow with input as {"agent": {"role": "planning", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "mock.execute", "approval_valid": true}
}

test_devops_unapproved_denied if {
    not allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "mock.execute", "environment": "sandbox", "approval_valid": false}
}

test_prod_execution_denied if {
    not allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "mock.execute", "environment": "prod", "approval_valid": true}
}

test_devops_approved_mock_allowed if {
    allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "mock.execute", "environment": "sandbox", "approval_valid": true}
}

test_planning_terraform_plan_allowed if {
    allow with input as {"agent": {"role": "planning", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "terraform.plan"}
}

test_devops_live_tools_require_approval_and_non_prod if {
    allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "terraform.apply", "environment": "sandbox", "approval_valid": true}
    allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "helm.deploy", "environment": "sandbox", "approval_valid": true}
    allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "argocd.sync", "environment": "sandbox", "approval_valid": true}
    allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "k8s.provision", "environment": "sandbox", "approval_valid": true}
    allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "k8s.teardown", "environment": "sandbox", "approval_valid": true}
    not allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "k8s.teardown", "environment": "prod", "approval_valid": true}
    not allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "terraform.apply", "environment": "sandbox", "approval_valid": false}
    not allow with input as {"agent": {"role": "devops", "workflow_id": "w1"}, "workflow_id": "w1", "tool": "helm.deploy", "environment": "prod", "approval_valid": true}
}
