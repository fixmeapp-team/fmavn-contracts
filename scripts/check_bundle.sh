#!/bin/sh
# Fails when dist/openapi.yaml is not what `npm run bundle` makes of openapi/.
set -eu

fresh_folder=$(mktemp -d)
trap 'rm -rf "$fresh_folder"' EXIT

npx redocly bundle main --output "$fresh_folder/openapi.yaml" >"$fresh_folder/bundle.log" 2>&1 || {
  cat "$fresh_folder/bundle.log"
  exit 1
}

if ! diff -u dist/openapi.yaml "$fresh_folder/openapi.yaml"; then
  echo "dist/openapi.yaml is out of date: run 'npm run bundle' and commit the result"
  exit 1
fi
echo "dist/openapi.yaml is up to date"
