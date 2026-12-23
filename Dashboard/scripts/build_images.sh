#!/bin/bash
##############################
# Build the container images #
##############################
# Usage: scripts/build_images.sh <dir> [BUILD_ARG=value ...]
set -euo pipefail
source "$(dirname "$0")/_images.sh"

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
  echo "Building $IMAGE:$APP_VERSION from $FILE"
  docker buildx build --progress=plain --no-cache -t "$IMAGE:$APP_VERSION" -f "$FILE" \
    -o type=image --platform=linux/amd64 ${BUILD_ARGS[@]+"${BUILD_ARGS[@]}"} .
done
