#!/usr/bin/env python3
"""Generate registry/index.json and registry/presentation.json from package-local metadata and files."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-[0-9A-Za-z.-]+)?$")
RISKS = {"read-only", "write-safe", "externally-visible", "destructive", "credential-related"}
PACKAGE_METADATA_KEYS = {
    "$schema",
    "schemaVersion",
    "version",
    "description",
    "descriptionI18n",
    "descriptionSource",
    "compatibility",
    "safety",
    "linkedHarness",
    "presentation",
}
# What the skill library shows people. Kept out of index.json: deployed servers reject an index with unknown fields.
PRESENTATION_CATEGORIES = ("documents", "media", "tools", "research", "security", "clawpod")
PRESENTATION_TEXT_LIMITS = {"name": 40, "summary": 90, "about": 500, "requires": 90}
PRESENTATION_EXAMPLE_LIMIT = 120
FEATURE_TEXT_LIMITS = {"label": 20, "headline": 40}
# The library opens with one row of two banners.
FEATURE_COUNT_LIMIT = 2
ICON_NAME = "icon.svg"
ICON_MAX_BYTES = 8192
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
ICON_ELEMENTS = {
    "svg", "g", "defs", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon",
    "linearGradient", "radialGradient", "stop", "clipPath", "mask",
}
IGNORED_PARTS = {"tests", "__pycache__", ".git"}
IGNORED_FILES = {"capability.json", ".DS_Store"}


class SyncError(ValueError):
    pass


def load_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SyncError(f"missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SyncError(f"invalid JSON in {path}: {exc}") from exc


def parse_skill_frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        raise SyncError(f"{path} must start with YAML frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise SyncError(f"{path} has unclosed YAML frontmatter") from exc

    metadata: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise SyncError(f"{path} has malformed frontmatter: {line}")
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"\'')
    if set(metadata) != {"name", "description"}:
        raise SyncError(f"{path} frontmatter must contain only name and description")
    return metadata


def validate_package_metadata(path: Path, value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise SyncError(f"{path} must contain an object")
    required = {"schemaVersion", "version", "description", "compatibility", "safety"}
    missing = required - value.keys()
    extra = value.keys() - PACKAGE_METADATA_KEYS
    if missing:
        raise SyncError(f"{path} missing fields: {', '.join(sorted(missing))}")
    if extra:
        raise SyncError(f"{path} has unknown fields: {', '.join(sorted(extra))}")
    if value["schemaVersion"] != 1:
        raise SyncError(f"{path} schemaVersion must equal 1")

    version = value["version"]
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        raise SyncError(f"{path} version must be semantic version text")
    description = value["description"]
    if not isinstance(description, str) or not 10 <= len(description) <= 500:
        raise SyncError(f"{path} description must contain 10-500 characters")
    if "descriptionI18n" in value:
        translations = value["descriptionI18n"]
        if not isinstance(translations, dict) or set(translations) != {"ko"}:
            raise SyncError(f"{path} descriptionI18n requires only ko; en is generated from descriptionSource")
        korean = translations["ko"]
        if not isinstance(korean, str) or not 10 <= len(korean) <= 500 or korean != korean.strip():
            raise SyncError(f"{path} descriptionI18n.ko must contain 10-500 characters without surrounding whitespace")
    description_source = value.get("descriptionSource", "package-metadata")
    if description_source not in {"package-metadata", "skill-frontmatter"}:
        raise SyncError(f"{path} descriptionSource must be package-metadata or skill-frontmatter")

    compatibility = value["compatibility"]
    if not isinstance(compatibility, dict) or set(compatibility) - {"openclaw"}:
        raise SyncError(f"{path} compatibility has invalid fields")
    if not isinstance(compatibility.get("openclaw"), str) or not compatibility["openclaw"]:
        raise SyncError(f"{path} compatibility.openclaw is required")

    safety = value["safety"]
    if not isinstance(safety, dict) or set(safety) != {"risk", "approvalRequired"}:
        raise SyncError(f"{path} safety requires only risk and approvalRequired")
    if safety["risk"] not in RISKS or not isinstance(safety["approvalRequired"], bool):
        raise SyncError(f"{path} safety contains invalid values")
    linked = value.get("linkedHarness")
    if linked is not None and (
        not isinstance(linked, dict) or set(linked) != {"id", "version"}
        or not isinstance(linked.get("id"), str) or not NAME.fullmatch(linked["id"])
        or not isinstance(linked.get("version"), str) or not SEMVER.fullmatch(linked["version"])
    ):
        raise SyncError(f"{path} linkedHarness must contain valid id and version")
    if "presentation" in value:
        validate_presentation(path, value["presentation"])
    return value


def validate_localized(label: str, value: object, limit: int) -> None:
    if not isinstance(value, dict) or set(value) != {"en", "ko"}:
        raise SyncError(f"{label} requires only en and ko")
    for language, text in value.items():
        if not isinstance(text, str) or not 1 <= len(text) <= limit or text != text.strip() or "\n" in text:
            raise SyncError(f"{label}.{language} must be one line of 1-{limit} characters without surrounding whitespace")


def validate_presentation(path: Path, value: object) -> None:
    label = f"{path} presentation"
    required = {"category", "name", "summary", "examples", "about"}
    if not isinstance(value, dict) or required - value.keys() or value.keys() - required - {"requires", "feature"}:
        raise SyncError(f"{label} requires {', '.join(sorted(required))} and allows only requires and feature besides")
    if value["category"] not in PRESENTATION_CATEGORIES:
        raise SyncError(f"{label}.category must be one of {', '.join(PRESENTATION_CATEGORIES)}")
    for field, limit in PRESENTATION_TEXT_LIMITS.items():
        if field in value:
            validate_localized(f"{label}.{field}", value[field], limit)
    if "feature" in value:
        feature = value["feature"]
        if not isinstance(feature, dict) or set(feature) != set(FEATURE_TEXT_LIMITS):
            raise SyncError(f"{label}.feature requires a label and a headline")
        for field, limit in FEATURE_TEXT_LIMITS.items():
            validate_localized(f"{label}.feature.{field}", feature[field], limit)
    examples = value["examples"]
    if not isinstance(examples, dict) or set(examples) != {"en", "ko"} or not all(isinstance(items, list) for items in examples.values()):
        raise SyncError(f"{label}.examples requires an en and a ko array")
    if len(examples["en"]) != len(examples["ko"]) or not 1 <= len(examples["en"]) <= 3:
        raise SyncError(f"{label}.examples requires 1-3 sentences, as many in en as in ko")
    for position, (english, korean) in enumerate(zip(examples["en"], examples["ko"])):
        validate_localized(f"{label}.examples[{position}]", {"en": english, "ko": korean}, PRESENTATION_EXAMPLE_LIMIT)


def read_icon(path: Path) -> str:
    """The icon travels inside an API answer and is drawn as an image, so it is small, square, and only shapes."""
    if path.stat().st_size > ICON_MAX_BYTES:
        raise SyncError(f"{path} must be at most {ICON_MAX_BYTES} bytes")
    source = path.read_text(encoding="utf-8").strip()
    if not source.startswith("<svg") or "<!" in source or "<?" in source:
        raise SyncError(f"{path} must be a bare <svg> element without comments, doctype, or processing instructions")
    try:
        root = ElementTree.fromstring(source)
    except ElementTree.ParseError as exc:
        raise SyncError(f"{path} is not valid XML: {exc}") from exc
    if not re.fullmatch(r"0 0 ([1-9][0-9]*) \1", root.get("viewBox", "")):
        raise SyncError(f'{path} needs a square viewBox such as "0 0 48 48"')
    for element in root.iter():
        namespace, _, name = element.tag.rpartition("}")
        if namespace != "{" + SVG_NAMESPACE or name not in ICON_ELEMENTS:
            raise SyncError(f"{path} may not contain <{name}>")
        for attribute, text in element.attrib.items():
            if attribute.startswith(("on", "{")) or attribute in {"style", "href", "class"}:
                raise SyncError(f"{path} may not use the {attribute} attribute")
            if "url(" in text and not re.fullmatch(r"url\(#[A-Za-z][\w-]*\)", text):
                raise SyncError(f"{path} may only reference its own gradients, clips, and masks")
    return source


def package_files(package: Path) -> list[dict[str, str]]:
    files: list[dict[str, str]] = []
    for path in sorted(package.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(package)
        # The icon is for people, not agents: it is not installed, so drawing it again needs no new version.
        if path.name in IGNORED_FILES or path.suffix == ".pyc" or relative.as_posix() == ICON_NAME:
            continue
        if any(part in IGNORED_PARTS or part.startswith(".") for part in relative.parts):
            continue
        files.append(
            {
                "path": relative.as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    if not files:
        raise SyncError(f"{package} contains no distributable files")
    return files


def build_entry(root: Path, capability_type: str, package: Path) -> dict[str, object]:
    capability_id = package.name
    if not NAME.fullmatch(capability_id):
        raise SyncError(f"package name must be lowercase hyphenated text: {package}")

    metadata_path = package / "capability.json"
    metadata = validate_package_metadata(metadata_path, load_json(metadata_path))

    if capability_type == "skill":
        interface_path = package / "SKILL.md"
        interface = parse_skill_frontmatter(interface_path)
        if interface["name"] != capability_id:
            raise SyncError(f"{interface_path} name must match package directory")
    else:
        interface_path = package / "harness.json"
        interface = load_json(interface_path)
        if not isinstance(interface, dict) or interface.get("name") != capability_id:
            raise SyncError(f"{interface_path} name must match package directory")
        if interface.get("version") != metadata["version"]:
            raise SyncError(f"{interface_path} version must match capability.json")
        entrypoint = interface.get("entrypoint")
        if not isinstance(entrypoint, str) or not (package / entrypoint).is_file():
            raise SyncError(f"{interface_path} entrypoint is missing")

    if capability_type != "skill" and metadata.get("linkedHarness") is not None:
        raise SyncError(f"{metadata_path} linkedHarness is valid only for skills")
    if capability_type != "skill" and "presentation" in metadata:
        raise SyncError(f"{metadata_path} presentation is valid only for skills")
    description_source = metadata.get("descriptionSource", "package-metadata")
    if capability_type != "skill" and description_source != "package-metadata":
        raise SyncError(f"{metadata_path} descriptionSource=skill-frontmatter is valid only for skills")
    description = interface["description"] if description_source == "skill-frontmatter" else metadata["description"]
    entry = {
        "id": capability_id,
        "type": capability_type,
        "version": metadata["version"],
        "description": description,
        "path": package.relative_to(root).as_posix(),
        "compatibility": metadata["compatibility"],
        "safety": metadata["safety"],
        "files": package_files(package),
    }
    if "descriptionI18n" in metadata:
        entry["descriptionI18n"] = {"en": description, "ko": metadata["descriptionI18n"]["ko"]}
    if metadata.get("linkedHarness") is not None:
        entry["linkedHarness"] = metadata["linkedHarness"]
    return entry


def package_directories(root: Path, collection: str) -> list[Path]:
    base = root / collection
    if not base.is_dir():
        raise SyncError(f"missing package directory: {base}")
    return sorted(path for path in base.iterdir() if path.is_dir() and not path.name.startswith("."))


def generate_registry(root: Path) -> dict[str, object]:
    capabilities: list[dict[str, object]] = []
    for capability_type, collection in (("skill", "skills"), ("harness", "harnesses")):
        for package in package_directories(root, collection):
            capabilities.append(build_entry(root, capability_type, package))
    capabilities.sort(key=lambda item: (0 if item["type"] == "skill" else 1, item["id"], item["version"]))
    available = {(item["type"], item["id"], item["version"]) for item in capabilities}
    for item in capabilities:
        linked = item.get("linkedHarness")
        if linked and ("harness", linked["id"], linked["version"]) not in available:
            raise SyncError(f"linked harness {linked['id']}@{linked['version']} is missing for skill {item['id']}")
    return {
        "$schema": "../schemas/registry.schema.json",
        "schemaVersion": 1,
        "capabilities": capabilities,
    }


def generate_presentations(root: Path) -> dict[str, object]:
    skills: dict[str, object] = {}
    for package in package_directories(root, "skills"):
        path = package / "capability.json"
        metadata = validate_package_metadata(path, load_json(path))
        if "presentation" in metadata:
            skills[package.name] = dict(metadata["presentation"])
            if (package / ICON_NAME).exists():
                skills[package.name]["icon"] = read_icon(package / ICON_NAME)
        elif (package / ICON_NAME).exists():
            raise SyncError(f"{package / ICON_NAME} needs a presentation in {path.name}")
    featured = sorted(name for name, shown in skills.items() if "feature" in shown)
    if len(featured) > FEATURE_COUNT_LIMIT:
        raise SyncError(f"at most {FEATURE_COUNT_LIMIT} skills may have a feature: {', '.join(featured)}")
    return {"$schema": "../schemas/presentation.schema.json", "schemaVersion": 1, "skills": skills}


def render_registry(registry: dict[str, object]) -> str:
    return json.dumps(registry, ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true", help="fail when a generated file is stale")
    parser.add_argument("--stdout", action="store_true", help="print the generated index without writing")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    try:
        generated = {
            "registry/index.json": render_registry(generate_registry(root)),
            "registry/presentation.json": render_registry(generate_presentations(root)),
        }
    except (OSError, SyncError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.stdout:
        print(generated["registry/index.json"], end="")
        return 0

    stale = False
    for name, rendered in generated.items():
        target = root / name
        current = target.read_text(encoding="utf-8") if target.exists() else ""
        if current == rendered:
            print(f"OK: {name} is synchronized")
        elif args.check:
            stale = True
            print(f"ERROR: {name} is stale; run python3 scripts/sync_registry.py", file=sys.stderr)
            diff = difflib.unified_diff(current.splitlines(), rendered.splitlines(), fromfile=name, tofile="generated")
            print("\n".join(diff), file=sys.stderr)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(rendered, encoding="utf-8")
            print(f"UPDATED: {name}")
    return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
