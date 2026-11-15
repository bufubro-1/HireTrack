#!/usr/bin/env bash
set -euo pipefail

design_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "${PLANTUML_JAR:-}" || ! -f "$PLANTUML_JAR" ]]; then
  printf 'Set PLANTUML_JAR to the local PlantUML 1.2025.10 JAR.\n' >&2
  exit 1
fi

if version="$(java -Djava.awt.headless=true -jar "$PLANTUML_JAR" -version)"; then
  :
else
  version_status=$?
  # This version's diagnostic checks Graphviz even when sources use Smetana.
  # Accept only that known diagnostic; source validation still must succeed.
  if [[ $version_status -ne 16 || "$version" != *'Error: Dot executable does not exist'* ]]; then
    printf '%s\n' "$version" >&2
    exit "$version_status"
  fi
fi
if [[ "$version" != *'PlantUML version 1.2025.10 '* ]]; then
  printf 'Expected PlantUML 1.2025.10.\n' >&2
  exit 1
fi

sources=("$design_dir"/arch/*.puml "$design_dir"/class/*.puml "$design_dir"/sequence/*.puml)
if [[ ${#sources[@]} -ne 17 ]]; then
  printf 'Expected seventeen design sources; found %s.\n' "${#sources[@]}" >&2
  exit 1
fi
if ! command -v rsvg-convert >/dev/null; then
  printf 'PNG previews require rsvg-convert (librsvg).\n' >&2
  exit 1
fi
java -Djava.awt.headless=true -jar "$PLANTUML_JAR" -checkonly "${sources[@]}"
mkdir -p "$design_dir/rendered"
java -Djava.awt.headless=true -jar "$PLANTUML_JAR" -tsvg -o "$design_dir/rendered" "${sources[@]}"
for source in "${sources[@]}"; do
  name="$(basename "$source" .puml)"
  rsvg-convert --background-color white --width 1800 \
    --output "$design_dir/rendered/$name.png" "$design_dir/rendered/$name.svg"
done
printf 'Validated and rendered %s SVGs and PNG previews with PlantUML 1.2025.10.\n' "${#sources[@]}"
