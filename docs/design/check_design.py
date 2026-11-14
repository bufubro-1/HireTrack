"""Check SDD-01 links, model/image correspondence and documented coverage.

Run from any directory with Python 3. This checks documentation artifacts,
not runtime behavior, UML semantics or human acceptance.
"""

from pathlib import Path
import re
import xml.etree.ElementTree as ET


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    design = root / "docs/design"
    report = root / "docs/CMPE331/SOFTWARE_DESIGN_REPORT.md"
    expected = {
        "COMPONENT_ARCHITECTURE",
        "TARGET_DEPLOYMENT",
        "RECRUITMENT_TYPES",
        "AI_PROCESSING_TYPES",
        "TARGET_DOMAIN",
        "WORKFLOW_TYPES",
        "INTERVIEW_SCORECARD_TYPES",
        "STORAGE_TYPES",
        "WORKER_TYPES",
        *(f"UC-{index:02}" for index in range(1, 9)),
    }
    sources = sorted(design.glob("*/*.puml"))
    images = sorted((design / "rendered").glob("*.svg"))
    previews = sorted((design / "rendered").glob("*.png"))
    problems: list[str] = []

    if len(sources) != len(expected) or {path.stem for path in sources} != expected:
        problems.append("Expected exactly the seventeen named model sources")
    if len(images) != len(expected) or {path.stem for path in images} != expected:
        problems.append("Expected exactly one SVG per named model source")
    if len(previews) != len(expected) or {path.stem for path in previews} != expected:
        problems.append("Expected exactly one PNG preview per named model source")
    for path in previews:
        if not path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            problems.append(f"Not a PNG preview: {path.name}")

    for path in sources:
        source = path.read_text()
        if source.count("@startuml ") != 1 or source.count("@enduml") != 1:
            problems.append(f"Invalid model boundary: {path.relative_to(root)}")
        if f"@startuml {path.stem}\n" not in source:
            problems.append(f"Output name differs from source stem: {path.name}")

    for path in images:
        try:
            svg = ET.parse(path).getroot()
        except ET.ParseError as error:
            problems.append(f"Malformed SVG {path.name}: {error}")
            continue
        if svg.tag != "{http://www.w3.org/2000/svg}svg":
            problems.append(f"Not an SVG root: {path.name}")
        if "syntax error" in " ".join(svg.itertext()).lower():
            problems.append(f"Renderer error image: {path.name}")

    report_text = report.read_text()
    embedded = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", report_text)
    resolved = {(report.parent / target).resolve() for target in embedded}
    if len(embedded) != len(expected) or resolved != {path.resolve() for path in previews}:
        problems.append("Report must embed every PNG preview exactly once")
    figure_numbers = re.findall(r"^\*Figure (\d+)\.", report_text, re.MULTILINE)
    if figure_numbers != [str(index) for index in range(1, len(expected) + 1)]:
        problems.append("Report figure captions must be numbered 1 through 17 in order")

    index = root / "docs/README.md"
    index_entry = "\n".join(
        line for line in index.read_text().splitlines()
        if line.startswith(("- **Software design — SDD-01:", "**10 November 2026 — AWS-MVP-01:", "**10 November 2026 — SDD-D01:"))
        or "architecture/AWS_TRANSITION.md#" in line
        or "design/arch/TARGET_DEPLOYMENT.puml" in line
    )
    if not index_entry:
        problems.append("Missing SDD-01 documentation index entry")
    decision = root / "docs/decisions.md"
    transition = root / "docs/architecture/AWS_TRANSITION.md"
    decision_text = decision.read_text().split("## Açık ortak kararlar", 1)[0]
    transition_text = transition.read_text().split("## Historical schedule update", 1)[0]
    for path, content in ((report, report_text), (decision, decision_text), (transition, transition_text)):
        for selected in ("AWS-MVP-01", "eu-central-1", "europe-west1", "EC2", "S3", "SecureString", "OIDC", "160"):
            if selected not in content:
                problems.append(f"Missing accepted choice {selected} in {path.relative_to(root)}")
    # Frankfurt remains in the original dated records; current design is Stockholm.
    deployment = design / "arch/TARGET_DEPLOYMENT.puml"
    for path, content in (
        (report, report_text),
        (decision, decision_text),
        (transition, transition_text),
        (deployment, deployment.read_text()),
    ):
        for selected in ("AWS-REGION-01", "eu-north-1"):
            if selected not in content:
                problems.append(f"Missing current region {selected} in {path.relative_to(root)}")
    if "eu-central-1" in deployment.read_text() or "Frankfurt" in deployment.read_text():
        problems.append("Deployment model still uses the superseded Frankfurt region")
    behavior_text = decision_text.split("## SDD-D01", 1)[-1].split("## AWS-MVP-01", 1)[0]
    for path, content in ((report, report_text), (decision, behavior_text)):
        for selected in ("SDD-D01", "gemini-3.6-flash", "gemini-embedding-001", "SES", "ECR", "CloudWatch", "30 days", "409", "422"):
            # The heading delimiter above is omitted from behavior_text.
            if selected == "SDD-D01" and path == decision:
                continue
            if selected not in content:
                problems.append(f"Missing accepted behavior {selected} in {path.relative_to(root)}")
    verification = design / "VERIFICATION.md"
    if not verification.exists():
        problems.append("Missing companion verification record")
    for path, content in (
        (report, report_text),
        (design / "README.md", (design / "README.md").read_text()),
        (verification, verification.read_text() if verification.exists() else ""),
        (index, index_entry),
        (decision, decision_text),
        (transition, transition_text),
    ):
        for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", content):
            if target.startswith(("https://", "http://")):
                continue
            relative = target.split("#", 1)[0]
            linked_path = path.parent / relative if relative else path
            if not linked_path.exists():
                problems.append(f"Missing link in {path.relative_to(root)}: {target}")
            elif "#" in target and linked_path.suffix == ".md":
                fragment = target.split("#", 1)[1]
                headings = re.findall(r"^#{1,6}\s+(.+)$", linked_path.read_text(), re.MULTILINE)
                anchors = {
                    re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
                    for heading in headings
                }
                if fragment not in anchors:
                    problems.append(f"Missing heading in {path.relative_to(root)}: {target}")
        if content.count("```") % 2:
            problems.append(f"Unbalanced code fences: {path.relative_to(root)}")

    for index in range(1, 9):
        if f"| UC-{index:02} |" not in report_text:
            problems.append(f"Missing UC-{index:02} traceability row")
    for index in range(1, 10):
        if f"| NFR-{index:02} —" not in report_text:
            problems.append(f"Missing NFR-{index:02} decision row")

    if problems:
        raise SystemExit("FAIL:\n" + "\n".join(problems))
    print("PASS: 17 sources/SVGs/PNG previews/embedded images; figures 1–17; task links/anchors; UC 8/8; NFR 9/9; AWS-MVP-01 / SDD-D01 choices in report/records.")


if __name__ == "__main__":
    main()
