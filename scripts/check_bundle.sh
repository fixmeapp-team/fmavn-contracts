#!/bin/sh
# Fails when dist/ is not what `npm run bundle` makes of openapi/ and asyncapi/.
set -eu

fresh_folder=$(mktemp -d)
trap 'rm -rf "$fresh_folder"' EXIT

check_bundle_file() {
  npx redocly bundle "$1" --output "$fresh_folder/$2" >"$fresh_folder/bundle.log" 2>&1 || {
    cat "$fresh_folder/bundle.log"
    exit 1
  }
  if ! diff -u "dist/$2" "$fresh_folder/$2"; then
    echo "dist/$2 is out of date: run 'npm run bundle' and commit the result"
    exit 1
  fi
  echo "dist/$2 is up to date"
}

check_bundle_file main openapi.yaml
check_bundle_file realtime asyncapi.yaml
