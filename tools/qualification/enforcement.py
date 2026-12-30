"""Inspect supplied main-branch rules and named SCES checks without network access."""

import re


SCES_CONTEXT = "Evidence / SCES validation"
ACTIONS_APP_ID = 15368
_REQUIRED = {"pull_request", "deletion", "non_fast_forward"}


def _sha(value):
    return (type(value) is str and re.fullmatch("[0-9a-f]{40}", value) is not None
            and value != "0" * 40)


def _text(value):
    return type(value) is str and bool(value.strip())


def _actions(value):
    return type(value) is int and value == ACTIONS_APP_ID


def _source_matches(rule, repository):
    # A reduced rule without source metadata depends on the caller's collection scope.
    if "ruleset_source_type" not in rule and "ruleset_source" not in rule:
        return True
    kind, source = rule.get("ruleset_source_type"), rule.get("ruleset_source")
    return ((kind == "Repository" and source == repository)
            or (kind == "Organization" and source == "software-commons"))


def inspect_rules(repository: str, rules: list[dict], observations: list[dict], head: str) -> dict:
    """Report two independent results. Neither establishes review or publication authority."""
    if (type(repository) is not str
            or not re.fullmatch(r"software-commons/[a-z0-9._-]{1,100}", repository)
            or repository.split("/")[1] in {".", ".."}):
        raise ValueError("expected a canonical software-commons repository")
    if not _sha(head):
        raise ValueError("expected a full lowercase commit SHA")
    if type(rules) is not list or type(observations) is not list:
        raise ValueError("expected lists of effective rules and normalized checks")

    policy, checks = set(), set()
    kinds, requirements, approvals = set(), [], []
    for rule in rules:
        if type(rule) is not dict or not _text(rule.get("type")):
            policy.add("invalid_rule")
            continue
        if not _source_matches(rule, repository):
            policy.add("rule_source_mismatch")
            continue
        kind = rule["type"]
        params = rule.get("parameters", {})
        if type(params) is not dict:
            policy.add("invalid_rule")
            continue
        kinds.add(kind)
        if kind == "pull_request":
            count = params.get("required_approving_review_count")
            if type(count) is int and count >= 0:
                approvals.append(count)
            elif "required_approving_review_count" in params:
                policy.add("invalid_rule")
        if kind != "required_status_checks":
            continue
        required = params.get("required_status_checks")
        if type(required) is not list:
            policy.add("invalid_required_checks")
            continue
        for item in required:
            if type(item) is not dict or not _text(item.get("context")):
                policy.add("invalid_required_checks")
            elif item["context"] == SCES_CONTEXT:
                requirements.append((item.get("integration_id"), params))

    policy.update(_REQUIRED - kinds)
    if not requirements:
        policy.add("sces_requirement")
    elif len(requirements) > 1:
        policy.add("sces_requirement_ambiguous")
    else:
        app_id, params = requirements[0]
        if not _actions(app_id):
            policy.add("sces_requirement_app")
        if params.get("strict_required_status_checks_policy") is not True:
            policy.add("sces_requirement_strict")

    matches, off_head = [], 0
    for check in observations:
        if type(check) is not dict or not _text(check.get("name")):
            checks.add("invalid_observation")
            continue
        if check["name"] != SCES_CONTEXT:
            continue
        if not _sha(check.get("head")):
            checks.add("invalid_observation")
        elif check["head"] != head:
            off_head += 1
        else:
            matches.append(check)
    if not matches:
        checks.add("sces_observation_head" if off_head else "sces_observation")
    elif len(matches) > 1:
        checks.add("sces_observation_ambiguous")
    else:
        check = matches[0]
        if not _actions(check.get("app_id")):
            checks.add("sces_observation_app")
        if check.get("conclusion") not in ("success", "SUCCESS"):
            checks.add("sces_observation_success")

    return {
        "repository": repository,
        "head": head,
        "context": SCES_CONTEXT,
        "app_id": ACTIONS_APP_ID,
        "configured": not policy,
        "observed": not checks,
        "missing": sorted(policy | checks),
        "configuration_missing": sorted(policy),
        "observation_missing": sorted(checks),
        "required_matches": len(requirements),
        "observed_matches": len(matches),
        "off_head_matches": off_head,
        "merge_queue": "merge_queue" in kinds,
        "required_approving_review_counts": sorted(approvals),
    }
