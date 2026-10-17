#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
diagram_dir="$repo_root/docs/analysis"
output_dir="$diagram_dir/rendered"
temporary_dir="$(mktemp -d)"
trap 'rm -rf "$temporary_dir"' EXIT

if [[ -z "${PLANTUML_JAR:-}" || ! -f "$PLANTUML_JAR" ]]; then
  printf 'Set PLANTUML_JAR to a local PlantUML jar.\n' >&2
  exit 1
fi

mkdir -p "$output_dir"
awk '
  /^@startuml / {name = $2; output = directory "/" name ".puml"; copying = 1}
  copying {print > output}
  /^@enduml/ {close(output); copying = 0}
' directory="$temporary_dir" "$diagram_dir"/data/*.md "$diagram_dir"/behavior/*.md "$diagram_dir"/frontend/*.puml

JAVA_TOOL_OPTIONS=-Djava.awt.headless=true java -jar "$PLANTUML_JAR" -checkonly "$temporary_dir"/*.puml
JAVA_TOOL_OPTIONS=-Djava.awt.headless=true java -jar "$PLANTUML_JAR" -tsvg -o "$output_dir" "$temporary_dir"/*.puml
printf 'Rendered %s diagrams in %s\n' "$(find "$temporary_dir" -name '*.puml' | wc -l)" "$output_dir"
