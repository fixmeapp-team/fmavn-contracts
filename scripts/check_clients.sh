#!/bin/sh
# Generates the Dart and TypeScript clients from dist/openapi.yaml and compiles
# them. A generator can succeed and still write code that does not compile.
#
# Needs Docker. DOCKER_RUN_OPTIONS adds options to every `docker run`, for
# example for a network proxy.
set -eu

GENERATOR_IMAGE=openapitools/openapi-generator-cli:v7.25.0
DART_IMAGE=dart:3.12.1

client_folder=$(mktemp -d)
trap 'rm -rf "$client_folder"' EXIT

run_container() {
  # shellcheck disable=SC2086 # DOCKER_RUN_OPTIONS holds several options
  docker run --rm --user "$(id -u):$(id -g)" --env HOME=/tmp ${DOCKER_RUN_OPTIONS:-} "$@"
}

generate_client() {
  echo "Generating $1"
  if ! run_container --volume "$PWD/dist:/contract:ro" --volume "$client_folder:/clients" "$GENERATOR_IMAGE" \
    generate --input-spec /contract/openapi.yaml --generator-name "$1" --output "/clients/$1" \
    >"$client_folder/$1.log" 2>&1; then
    cat "$client_folder/$1.log"
    echo "$1 cannot generate a client from dist/openapi.yaml"
    exit 1
  fi
}

generate_client typescript-fetch
npx tsc --noEmit --strict --target es2022 --module esnext --moduleResolution bundler --lib es2022,dom \
  "$client_folder/typescript-fetch/index.ts"
echo "typescript-fetch compiles"

generate_client dart-dio
# The generated pubspec.yaml has version ranges; the lock file pins them.
cp scripts/clients/dart-dio.pubspec.lock "$client_folder/dart-dio/pubspec.lock"
run_container --env PUB_CACHE=/tmp/pub-cache --volume "$client_folder/dart-dio:/client" --workdir /client "$DART_IMAGE" sh -euc '
  dart pub get --enforce-lockfile >/tmp/step.log 2>&1 || { cat /tmp/step.log; exit 1; }
  dart run build_runner build >/tmp/step.log 2>&1 || { cat /tmp/step.log; exit 1; }
  dart analyze --no-fatal-warnings
'
echo "dart-dio compiles"
