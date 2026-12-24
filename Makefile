.PHONY: kind-up kind-down

CLUSTER_NAME ?= deskmind

kind-up:
	docker build -t deskmind:local .
	kind create cluster --name $(CLUSTER_NAME)
	kind load docker-image deskmind:local --name $(CLUSTER_NAME)
	kubectl apply -f k8s/configmap.yaml
	kubectl apply -f k8s/secret.example.yaml
	kubectl apply -f k8s/deployment.yaml
	kubectl apply -f k8s/service.yaml
	kubectl rollout status deployment/deskmind-api --timeout=120s

kind-down:
	kind delete cluster --name $(CLUSTER_NAME)
