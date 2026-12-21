# Task 5 — Probes, Rolling Updates, PDB & GitOps with Argo CD

## Overview

Task 5 extends the web application deployment with Kubernetes health probes, graceful termination, rolling updates, a PodDisruptionBudget (PDB), continuous availability monitoring, and GitOps deployment using Argo CD.

The application is deployed in the `webapp-stack` namespace through the `webapp-task5` Helm chart.

**GitOps repository:** https://github.com/3zzazakl/webapp-gitops

**GitOps chart path:** `helm/webapp-task5`  
**Argo CD application:** `webapp-task5`

## Repository structure

```text
Task-5/
├── README.md
├── helm/webapp-task5/
│   ├── Chart.yaml
│   ├── values.yaml
│   └── templates/
│       ├── configmap.yaml
│       ├── deployment.yaml
│       └── networkpolicy.yaml
├── webapp/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py
│       └── static/
│           ├── index.html
│           └── style.css
└── screenshots/
```

## 1. Health probes

The application exposes:

- `/health` — startup and liveness probes.
- `/ready` — readiness probe.

The Deployment configures startup, liveness, and readiness probes to control initialization, detect unhealthy containers, and prevent traffic from reaching pods that are not ready.

## 2. Rolling updates and graceful shutdown

The Deployment uses:

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0
```

This allows Kubernetes to create an additional pod during an update while keeping the existing available replicas running.

A `preStop` hook provides a short delay before termination, and the pod has a termination grace period for graceful shutdown.

## 3. PodDisruptionBudget

The chart creates a PDB named `webapp-api-task5` with:

```yaml
minAvailable: 1
```

Verified cluster status:

- Current healthy pods: 2
- Desired healthy pods: 1
- Allowed disruptions: 1
- Deployment availability: 2/2

This confirms the PDB permits one voluntary disruption while preserving at least one available application replica.

## 4. Continuous availability monitoring

The `task5-monitor` pod continuously sends HTTP requests to:

```text
http://webapp-api-task5.webapp-stack.svc.cluster.local/health
```

It was used during the tested rollout, GitOps release, self-healing, and rollback operations. The observed requests returned HTTP 200, with zero reported errors during those verification periods.

The monitor was intentionally kept running after the tests for final verification.

## 5. GitOps deployment with Argo CD

The Helm chart is maintained in the separate repository:

https://github.com/3zzazakl/webapp-gitops

Argo CD application configuration:

- Application: `webapp-task5`
- Namespace: `argocd`
- Repository: `https://github.com/3zzazakl/webapp-gitops.git`
- Revision: `main`
- Chart path: `helm/webapp-task5`
- Destination namespace: `webapp-stack`
- Automated sync: enabled
- Self-healing: enabled
- Pruning: enabled

The final application status was verified as `Synced` and `Healthy`.

After Argo CD became the owner of the Task-5 deployment, Git was used as the source of truth for subsequent Task-5 releases.

## 6. GitOps release verification

A version-tagged release was prepared using:

```text
localhost/webapp-api:task5-v5
```

The image was imported into the Kind node's container runtime. The GitOps chart was updated to reference `task5-v5`, committed, and pushed.

Argo CD detected the Git change and deployed the release. Verification showed:

- Deployment replicas available: 2/2
- Task-5 pods running and ready
- Argo CD status: Synced / Healthy
- Monitor requests: HTTP 200, zero observed errors

**Note:** The v5 release was a version-tag/configuration release. The application source code was unchanged from v4 for this demonstration.

## 7. Self-healing verification

To test Argo CD self-healing, the Deployment was manually scaled down:

```bash
kubectl scale deployment webapp-api-task5 \
  -n webapp-stack --replicas=1
```

Argo CD detected the live-state difference and restored the desired replica count from Git. The Deployment returned to 2/2 available replicas, and Argo CD returned to Synced / Healthy.

## 8. Git revert and rollback verification

The v5 release was reverted in the GitOps repository using:

```bash
git revert --no-edit 988cb2a
git push origin main
```

After Argo CD refreshed the repository, it reconciled the cluster to the reverted configuration.

The rollback was verified:

- Deployment image: `localhost/webapp-api:task5-v4`
- ConfigMap application version: `task5-v4`
- Deployment replicas: 2/2
- Pods: Running and Ready
- Argo CD: Synced / Healthy
- Monitor: HTTP 200 responses, zero observed errors

Git history:

```text
e919a93 Revert "Release Task 5 application v5"
988cb2a Release Task 5 application v5
21f6bac Add Task 5 Helm chart and Argo CD application
```

## 9. Node drain test — limitation

A real node-drain demonstration was not performed.

The current Kind cluster (`dev`) has only one node, `dev-control-plane`. It also hosts other course workloads and databases. Draining this node could affect unrelated workloads and leave pods unschedulable because there is no second worker node.

Host resources were also limited during final verification. The node-drain test was therefore deferred rather than risking the existing course environment.

The PDB configuration and allowed-disruptions status were verified, but this is not claimed as a successful node-drain test. A proper demonstration requires a suitable multi-node test cluster with enough resources and appropriate workload placement.

## 10. Verification commands

```bash
kubectl get deployment webapp-api-task5 -n webapp-stack

kubectl get pods -n webapp-stack \
  -l app.kubernetes.io/name=webapp-api-task5

kubectl describe pdb webapp-api-task5 -n webapp-stack

kubectl get pod task5-monitor -n webapp-stack

kubectl get application webapp-task5 -n argocd
```

## 11. Evidence screenshots

The `screenshots/` directory contains captured evidence, including:

- `01-cluster-recovery.png`
- `argocd-installation.png`
- `argocd-synced-healthy.png`
- `argocd-self-heal.png`
- `argocd-gitops-release.png`
- `argocd-git-revert-rollback.png`
- `task5-in-cluster-monitor-baseline.png`
- `task5-zero-downtime-rollout.png`
- `task5-pdb-verification.png`

Additional rollout and self-healing screenshots are also retained.

## Final status

| Requirement | Status |
|---|---|
| Startup, liveness, readiness probes | Configured |
| Rolling update strategy | Configured and tested |
| Graceful termination | Configured |
| PodDisruptionBudget | Verified |
| Continuous HTTP monitoring | Verified during tested operations |
| Argo CD automated synchronization | Verified |
| Argo CD self-healing | Verified |
| Git-based release | Verified |
| Git revert rollback | Verified |
| Actual multi-node drain demonstration | Deferred — single-node cluster |
