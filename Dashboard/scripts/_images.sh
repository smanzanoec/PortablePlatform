# Shared helpers for build_images.sh and push_images.sh.

# Dockerfile -> $IMAGE_NAME (default: bbot-dashboard); Dockerfile_<name> -> <name>
image_name_for() {
  local file
  file=$(basename "$1")
  if [[ "$file" == Dockerfile_* ]]; then
    echo "${file#Dockerfile_}"
  else
    echo "${IMAGE_NAME:-bbot-dashboard}"
  fi
}

find_dockerfiles() {
  find . -maxdepth 2 -type f \( -name 'Dockerfile' -o -name 'Dockerfile_*' \) | sort
}

app_version() {
  echo "$(date +%d%m%Y-%H%M%S)-${CI_PIPELINE_IID:-local}-${CI_JOB_ID:-0}-${CI_ENVIRONMENT_NAME:-dev}"
}

build_args_from() {
  BUILD_ARGS=()
  for arg in "$@"; do
    BUILD_ARGS+=(--build-arg "$arg")
  done
}
