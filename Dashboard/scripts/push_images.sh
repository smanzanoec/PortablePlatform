#!/bin/bash
############################
# Push the container image #
############################
# Usage: REGISTRY_IMAGE=registry.example.com/group/project scripts/push_images.sh <dir> [BUILD_ARG=value ...]
set -euo pipefail
source "$(dirname "$0")/_images.sh"

: "${REGISTRY_IMAGE:?Set REGISTRY_IMAGE to the registry path to push to}"
DOCKERFILES_DIR=${1:?Usage: $0 <dir> [BUILD_ARG=value ...]}
shift
build_args_from "$@"

if [ ! -d "$DOCKERFILES_DIR" ]; then
  echo "Directory $DOCKERFILES_DIR does not exist."
  exit 1
fi
cd "$DOCKERFILES_DIR"

DOCKERFILES=$(find_dockerfiles)
if [ -z "$DOCKERFILES" ]; then
  echo "No Dockerfiles found in $DOCKERFILES_DIR"
  exit 1
fi

APP_VERSION=$(app_version)
for FILE in $DOCKERFILES; do
  IMAGE=$(image_name_for "$FILE")
  TAG="$REGISTRY_IMAGE/$IMAGE:$APP_VERSION"
  echo "Building and pushing $TAG from $FILE"
  docker buildx build --progress=plain --no-cache -t "$TAG" -f "$FILE" \
    -o type=image --platform=linux/amd64 ${BUILD_ARGS[@]+"${BUILD_ARGS[@]}"} .
  docker push "$TAG"
done
