"""Plan parallel work and flag stale references in proposed SCES successors."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def key(item):
    kind, name, rev = (item[field] for field in ("kind", "id", "revision"))
    if not isinstance(kind, str) or not isinstance(name, str) or type(rev) is not int or rev < 1:
        raise ValueError("invalid revision")
    return kind, name, rev


def references(value):
    if isinstance(value, dict):
        if {"kind", "id", "revision"} <= value.keys() and value["kind"] in ("claim", "source"):
            yield key(value)
        for child in value.values():
            yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)
    elif isinstance(value, str) and value.lstrip().startswith(("{", "[")):
        try:
            nested = json.loads(value)
        except ValueError:
            return
        yield from references(nested)


def plan(records):
    targets, edges, parents = {}, [], defaultdict(set)
    for row in records:
        ref = key(row)
        if ref in targets or ref[2] < 2 or ref[0] not in ("source", "claim", "dependency"):
            raise ValueError(f"unexpected successor {ref}")
        targets[ref] = row
        if ref[0] == "dependency":
            edges.append((key(row["basis"]), key(row["claim"])))
    revisions = {(k, n): r for k, n, r in targets}
    claims = {ref for ref in targets if ref[0] == "claim"}
    if len(revisions) != len(targets):
        raise ValueError("overlapping successor revisions")

    def outdated(ref):
        return ref[:2] in revisions and ref not in targets

    external, bases = set(), defaultdict(set)
    for basis, target in edges:
        if target not in claims or outdated(basis) or basis[0] not in ("source", "claim"):
            raise ValueError(f"unbound dependency {basis} -> {target}")
        bases[target].add(basis)
        if basis not in targets:
            external.add(basis)
        elif basis[0] == "claim":
            parents[target].add(basis)
    issues, implicit = {}, []
    for claim in claims:
        embedded = set(references(list(targets[claim].values())))
        stale = {ref for ref in embedded if outdated(ref)}
        if not bases[claim]:
            raise ValueError(f"missing dependency for {claim}")
        for ref in sorted(embedded - stale - bases[claim]):
            implicit.append(dict(claim=claim, basis=ref))
            if ref in claims:
                parents[claim].add(ref)
            elif ref not in targets:
                external.add(ref)
        if stale:
            issues[claim] = sorted(stale)
    blocked = set(issues)
    while True:
        more = {c for c in claims - blocked if parents[c] & blocked}
        if not more:
            break
        blocked.update(more)
    batches, remaining = [], claims - blocked
    while remaining:
        ready = {c for c in remaining if not parents[c] & remaining}
        if not ready:
            break
        batches.append(sorted(ready))
        remaining -= ready
    return dict(proposed_batches=batches, external_inputs=sorted(external),
                embedded_only=sorted(implicit, key=lambda row: row["claim"]),
                stale_references=[dict(claim=c, references=issues[c]) for c in sorted(issues)],
                blocked=sorted(blocked), cyclic_or_dependent=sorted(remaining),
                claims=len(claims), dependencies=len(edges))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    rows, hashes = [], {}
    for kind in ("source", "claim", "dependency"):
        path = folder / ("dependencies.jsonl" if kind == "dependency" else kind + "s.jsonl")
        raw = path.read_bytes()
        hashes[path.name] = hashlib.sha256(raw).hexdigest()
        for line in raw.splitlines():
            record = json.loads(line)["draft"]
            if record["kind"] != kind:
                raise ValueError("wrong record file")
            rows.append(record)
    result = plan(rows)
    print(json.dumps(dict(inputs=hashes, **result), sort_keys=True))
    raise SystemExit(1 if result["blocked"] or result["cyclic_or_dependent"] else 0)
