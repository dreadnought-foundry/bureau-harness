"""The sandbox's Dependabot file, pinned (DRE-4829).

The fleet's house shape (DRE-2064, DRE-3829) has three legs per `updates:`
entry: a monthly schedule, one minor/patch group, and an `ignore` rule for
`"*"` covering `version-update:semver-major`. bureau-harness takes the first
two and leaves out the third on purpose. Its only version-constrained
dependency, `pytest==7.0.0`, is kept major-stale so Dependabot keeps one
genuine PR filed for bureau-pipeline's `dependabot_flow` harness scenario.
Dependabot's `ignore` has no "all except" form, so a `"*"` major ignore would
also cover pytest and stop the fixture being refiled.

A failing harness proof stops `stable` advancing for the whole fleet, so the
divergence cannot rest on a comment alone. These tests hold the file at its
shape, hold the reason beside it, and hold the one fact that makes the
divergence safe (one constrained dependency), so any of them moves only by a
change that fails here first.
"""

import re
import tomllib
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
DEPENDABOT = REPO / ".github" / "dependabot.yml"
PYPROJECT = REPO / "pyproject.toml"

MAJOR = "version-update:semver-major"


def config() -> dict:
    return yaml.safe_load(DEPENDABOT.read_text())


def pip_entry() -> dict:
    entries = config()["updates"]
    assert len(entries) == 1, (
        f"dependabot.yml has {len(entries)} entries — this sandbox updates one "
        "pip directory; a second ecosystem would need the house shape's "
        "major ignore, which this file is the documented exception to"
    )
    entry = entries[0]
    assert entry["package-ecosystem"] == "pip" and entry["directory"] == "/", entry
    return entry


def header() -> str:
    """The comment block above `version: 2`, lowercased, as one string."""
    lines = []
    for line in DEPENDABOT.read_text().splitlines():
        if not line.startswith("#"):
            break
        lines.append(line.lstrip("#").strip())
    return " ".join(lines).lower()


def test_pip_runs_monthly_with_the_house_limit():
    entry = pip_entry()
    assert entry["schedule"]["interval"] == "monthly", (
        "the house shape runs Dependabot monthly (DRE-2064): a weekly sweep "
        "costs a critic review per PR for churn nobody asked for"
    )
    assert entry["open-pull-requests-limit"] == 5, entry["open-pull-requests-limit"]


def test_routine_bumps_ride_one_minor_patch_group():
    groups = pip_entry()["groups"]
    assert list(groups) == ["pip-minor-patch"], (
        f"groups are {sorted(groups)} — the house shape has exactly one "
        "minor/patch group per ecosystem and directory"
    )
    group = groups["pip-minor-patch"]
    assert group["patterns"] == ["*"], group["patterns"]
    assert group["update-types"] == ["minor", "patch"], (
        "the group must hold minor and patch only — a major inside it would "
        "ride in with routine bumps and the pytest fixture would stop being "
        "its own PR"
    )


def test_no_ignore_rule_hides_majors_for_every_dependency():
    for rule in pip_entry().get("ignore") or []:
        assert not (
            rule.get("dependency-name") == "*"
            and MAJOR in (rule.get("update-types") or [])
        ), (
            'an ignore rule for "*" covering semver-major also covers '
            "pytest==7.0.0, the dependabot_flow fixture: Dependabot stops "
            "refiling it and the harness proof that advances `stable` for the "
            "whole fleet fails at setup"
        )


def test_the_divergence_is_explained_where_it_is_made():
    # Stems, not literals: the next editor may reword the comment, but not
    # delete the reason and keep the config.
    text = header()
    assert "dre-2064" in text, "the header must cite the house rule it departs from"
    assert "dependabot_flow" in text and "fixture" in text, (
        "the header must say the major stays open because it is the "
        "dependabot_flow harness fixture"
    )
    assert "scripts/dependabot_shape" in text, (
        "the header must name agent-bureau's scripts/dependabot_shape.py, the "
        "fleet reader that holds every roster repo to the three legs, so the "
        "next editor knows a machine elsewhere has an opinion about this file"
    )


def test_the_header_names_the_guard_that_actually_holds_the_fixture():
    text = header()
    assert "harness-fixture" in text and "banner" in text, (
        "the header must name the real guard on the fixture PR — the "
        "harness-fixture label and the do-not-close banner (DRE-7957)"
    )
    assert "reopen" in text and "dre-7957" in text, (
        "the header must say dependabot_flow's setup reopens a closed labeled "
        "fixture on its own (DRE-7957), so nobody reaches for a manual fix first"
    )


#: A dependency string that pins or bounds a version: `name==1.0`, `name>=1`,
#: `name~=1.2`, `name<2`, `name!=1.1`.
CONSTRAINED = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*(\[[^\]]*\])?\s*(==|>=|<=|~=|!=|<|>)")


def declared_dependencies() -> list[str]:
    """Every dependency string pyproject.toml declares, runtime and extras."""
    project = tomllib.loads(PYPROJECT.read_text()).get("project", {})
    found = list(project.get("dependencies") or [])
    for extra in (project.get("optional-dependencies") or {}).values():
        found.extend(extra)
    return found


def test_pytest_is_the_only_version_constrained_dependency():
    constrained = [
        m.group(1).lower()
        for spec in declared_dependencies()
        if (m := CONSTRAINED.match(spec))
    ]
    assert constrained == ["pytest"], (
        f"version-constrained dependencies are {constrained}: the missing "
        '"*" major ignore is safe only while pytest, the dependabot_flow '
        "fixture, is the one constrained dependency — a second one would "
        "auto-file majors and reopen the DRE-2064 walk-down here"
    )
