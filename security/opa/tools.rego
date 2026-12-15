package devops.tools

default allow := false

allow if {
    input.agent.role == "planning"
    input.agent.workflow_id == input.workflow_id
    input.tool in {"catalog.read", "terraform.plan"}
}

allow if {
    input.agent.role == "devops"
    input.agent.workflow_id == input.workflow_id
    input.tool in {"mock.execute", "terraform.apply", "terraform.destroy", "helm.deploy", "argocd.sync", "k8s.provision", "k8s.teardown"}
    input.environment != "prod"
    input.approval_valid == true
}
