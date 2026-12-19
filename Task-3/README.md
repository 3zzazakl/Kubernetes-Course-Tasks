# Task-3 — MySQL Read Replicas, RBAC, NetworkPolicy and Helm

## Architecture

- `mysql-write`: one MySQL 8.4 primary with binary logging and GTID enabled.
- `mysql-read`: two MySQL 8.4 replicas configured with GTID auto-positioning and read-only mode.
- `webapp-api-task3`: reads through `mysql-read`; inserts through `mysql-write`.
- `dev-user`: namespace-scoped Role and RoleBinding in `webapp-stack`.
- NetworkPolicies restrict MySQL ingress to Task-3 application pods.
- Helm chart: `helm/webapp-stack`.

The Task-3 resources use distinct names and independent StatefulSet PVCs. Existing Task-2 Deployment, Service, PVC, PV, ConfigMap and Secret are not modified.

## Build and deploy

From this directory:

```bash
podman build -t localhost/webapp-mysql:task3 ./mysql
podman build -t localhost/webapp-api:task3 ./webapp
kind load docker-image localhost/webapp-mysql:task3 --name dev
kind load docker-image localhost/webapp-api:task3 --name dev
helm lint ./helm/webapp-stack
helm upgrade --install webapp-task3 ./helm/webapp-stack \
  --namespace webapp-stack --wait --timeout 10m
```

## Verify

```bash
kubectl get pods,svc,statefulsets,deployments,pvc -n webapp-stack -o wide
kubectl exec -n webapp-stack mysql-write-0 -- \
  sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "SHOW BINARY LOG STATUS; SELECT @@global.gtid_mode;"'
kubectl exec -n webapp-stack mysql-read-0 -- \
  sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "SHOW REPLICA STATUS\\G"'
kubectl exec -n webapp-stack mysql-read-1 -- \
  sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "SHOW REPLICA STATUS\\G"'
kubectl port-forward -n webapp-stack svc/webapp-api-task3 18000:80
```

In another terminal, test write then read:

```bash
curl -sS -X POST http://127.0.0.1:18000/api/messages \
  -H 'Content-Type: application/json' \
  -d '{"author":"task3-test","content":"Replication verification"}'
curl -sS http://127.0.0.1:18000/api/messages
curl -sS http://127.0.0.1:18000/api/info
```

A successful replication check must show `Replica_IO_Running: Yes` and `Replica_SQL_Running: Yes` on both replicas, and the inserted row must appear in the GET response.

## RBAC user certificate

The chart binds the Kubernetes username `dev-user` to a read-only Role in `webapp-stack`. Kubernetes user certificates are cluster authentication material and are generated separately by the cluster administrator. Example:

```bash
openssl genrsa -out dev-user.key 2048
openssl req -new -key dev-user.key -out dev-user.csr -subj "/CN=dev-user"
CSR_B64=$(base64 -w0 dev-user.csr)
cat <<EOF | kubectl apply -f -
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: dev-user
spec:
  request: ${CSR_B64}
  signerName: kubernetes.io/kube-apiserver-client
  expirationSeconds: 31536000
  usages: ["client auth"]
EOF
kubectl certificate approve dev-user
kubectl get csr dev-user -o jsonpath='{.status.certificate}' | base64 -d > dev-user.crt
```

Create a dedicated kubeconfig using the cluster endpoint and CA from the administrator kubeconfig; do not commit private keys or certificates.

## NetworkPolicy enforcement note

The chart creates standard Kubernetes NetworkPolicy resources. The current Kind cluster uses `kindnet`; standard kindnet does not enforce NetworkPolicy. Therefore, policy objects can be inspected with `kubectl get networkpolicy`, but actual traffic isolation must not be claimed until a NetworkPolicy-capable CNI is installed and verified. Do not install or replace the cluster CNI as part of this chart deployment.

## Submission evidence

Save screenshots in `screenshots/` showing:
1. `kubectl get pods -n webapp-stack` with one primary, two replicas, and app pods Ready.
2. Both replica statuses showing IO and SQL threads running.
3. POST response followed by GET showing the new row.
4. `kubectl get networkpolicy,role,rolebinding -n webapp-stack`.
5. `helm list -n webapp-stack` and `helm status webapp-task3 -n webapp-stack`.

Never include private keys, kubeconfig credentials, or real passwords in screenshots.
