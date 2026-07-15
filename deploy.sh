#!/usr/bin/env bash
# SpectraFlow AI - Manual GCP Cloud Run deployment script
#
# Prerequisites:
#   1. gcloud CLI installed and authenticated: gcloud auth login
#   2. A GCP project with billing enabled
#   3. Docker installed locally (or use Cloud Build, see cloudbuild.yaml)
#
# Usage:
#   chmod +x deploy.sh
#   ./deploy.sh YOUR_GCP_PROJECT_ID [REGION]
#
set -euo pipefail

PROJECT_ID="${1:?Usage: ./deploy.sh <GCP_PROJECT_ID> [REGION]}"
REGION="${2:-us-central1}"
REPO="spectraflow"
BACKEND_SERVICE="spectraflow-backend"
FRONTEND_SERVICE="spectraflow-frontend"

echo "==> Setting active project to ${PROJECT_ID}"
gcloud config set project "${PROJECT_ID}"

echo "==> Enabling required GCP APIs (idempotent)"
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  aiplatform.googleapis.com

echo "==> Creating Artifact Registry repo (if it doesn't exist)"
gcloud artifacts repositories describe "${REPO}" --location="${REGION}" >/dev/null 2>&1 || \
  gcloud artifacts repositories create "${REPO}" \
    --repository-format=docker \
    --location="${REGION}" \
    --description="SpectraFlow AI container images"

gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

BACKEND_IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/backend:latest"
FRONTEND_IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/frontend:latest"

echo "==> Building & pushing backend image"
docker build -t "${BACKEND_IMAGE}" ./backend
docker push "${BACKEND_IMAGE}"

echo "==> Deploying backend to Cloud Run"
gcloud run deploy "${BACKEND_SERVICE}" \
  --image="${BACKEND_IMAGE}" \
  --region="${REGION}" \
  --platform=managed \
  --allow-unauthenticated \
  --memory=1Gi --cpu=1 \
  --min-instances=0 --max-instances=10 \
  --set-env-vars="GCP_PROJECT_ID=${PROJECT_ID},GCP_LOCATION=${REGION},ENVIRONMENT=production"

BACKEND_URL=$(gcloud run services describe "${BACKEND_SERVICE}" --region="${REGION}" --format='value(status.url)')
echo "==> Backend deployed at: ${BACKEND_URL}"

echo "==> Granting the backend's Cloud Run service account access to Vertex AI"
BACKEND_SA=$(gcloud run services describe "${BACKEND_SERVICE}" --region="${REGION}" --format='value(spec.template.spec.serviceAccountName)')
if [ -z "${BACKEND_SA}" ]; then
  PROJECT_NUMBER=$(gcloud projects describe "${PROJECT_ID}" --format='value(projectNumber)')
  BACKEND_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
fi
gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
  --member="serviceAccount:${BACKEND_SA}" \
  --role="roles/aiplatform.user" --quiet

echo "==> Building & pushing frontend image"
docker build -t "${FRONTEND_IMAGE}" ./frontend
docker push "${FRONTEND_IMAGE}"

echo "==> Deploying frontend to Cloud Run (BACKEND_API_URL points it at the live backend)"
gcloud run deploy "${FRONTEND_SERVICE}" \
  --image="${FRONTEND_IMAGE}" \
  --region="${REGION}" \
  --platform=managed \
  --allow-unauthenticated \
  --memory=256Mi \
  --min-instances=0 --max-instances=10 \
  --set-env-vars="BACKEND_API_URL=${BACKEND_URL}/api/v1"

FRONTEND_URL=$(gcloud run services describe "${FRONTEND_SERVICE}" --region="${REGION}" --format='value(status.url)')

echo "==> Locking down backend CORS to the deployed frontend origin"
gcloud run services update "${BACKEND_SERVICE}" \
  --region="${REGION}" \
  --set-env-vars="GCP_PROJECT_ID=${PROJECT_ID},GCP_LOCATION=${REGION},ENVIRONMENT=production,CORS_ORIGINS=${FRONTEND_URL}"

echo ""
echo "======================================================"
echo " SpectraFlow AI deployed successfully!"
echo " Frontend (Operator Dashboard): ${FRONTEND_URL}"
echo " Backend API + Swagger Docs:    ${BACKEND_URL}/docs"
echo "======================================================"
