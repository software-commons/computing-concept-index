"""Read-only lineage over ordered, independently pinned SCES release reports."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

from commons_engine import parse


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, 'unexpected artifact digest')
    return parse(raw)


def _load_snapshot(path, digest):
    report = checked(path, digest)
    require(report['repository'] == 'software-commons/computing-concept-index'
            and report['dataset'] == 'computing-concept-index'
            and report['synthetic'] is False
            and report['outcome'] == 'structure-and-recorded-review-qualified',
            'incompatible report')
    require(report['policy_sha256'] == '14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce',
            'unexpected evidence policy')
    stamp = report.get('evaluated_at')
    try:
        instant = datetime.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ')
    except (TypeError, ValueError) as exc:
        raise ValueError('invalid evaluated_at') from exc
    # strptime accepts unpadded fields. Only canonical UTC seconds sort by time.
    require(stamp == instant.isoformat() + 'Z', 'invalid evaluated_at')
    require(len(report['artifacts']) == 1, 'unexpected evidence layout')
    artifact = report['artifacts'][0]
    require(artifact['path'] == f"sces/releases/{report['release']}/claims.json",
            'unexpected claim path')
    rows = checked(path.parent / 'claims.json', artifact['sha256'])
    claims = [row['claim'] for row in rows]
    refs = [dict(kind=c['kind'], id=c['id'], revision=c['revision']) for c in claims]
    require(refs == report['claims'] and len({c['id'] for c in claims}) == len(claims)
            and len(claims) == report['coverage']['selected'], 'selection mismatch')
    return report, claims


def snapshot(path, digest):
    report, claims = _load_snapshot(path, digest)
    return report['dataset_version'], claims


def transition(previous, edition, claims):
    """Return a fresh view. A retired ID is permanent and never redirects."""
    current, events = {}, []
    for claim in claims:
        value = parse(claim['value'].encode())
        ref = dict(edition=edition, claim=claim['id'], revision=claim['revision'])
        if claim['predicate'] == 'lineage':
            events.append((value, ref))
            continue
        require(claim['predicate'] in ('contrast', 'relation'), 'unsupported claim shape')
        for side in ('left', 'right'):
            sense = value[side]
            uid = sense['id']
            require(uid not in previous or previous[uid]['state'] == 'active',
                    'retired identity reused')
            row = current.setdefault(uid, dict(state='active', sense=sense, evidence=[],
                                               history=previous.get(uid, {}).get('history', [])))
            require(row['sense'] == sense, 'inconsistent identity')
            row['evidence'].append(ref)

    processed, created = set(), set()
    for event, ref in events:
        kind, before, after = event['change'], event['before'], event['after']
        require(type(before) is list and type(after) is list and
                len(set(before)) == len(before) and len(set(after)) == len(after),
                'invalid lineage endpoints')
        m, n = len(before), len(after)
        require({'rename': m == n == 1 and before == after,
                 'replace': m == n == 1 and before != after,
                 'split': m == 1 and n > 1, 'merge': m > 1 and n == 1,
                 'retire': m == 1 and n == 0}.get(kind), 'invalid lineage shape')
        require(all(uid in previous and previous[uid]['state'] == 'active' for uid in before)
                and all(uid in current for uid in after), 'missing lineage endpoint')
        require(processed.isdisjoint(before), 'ambiguous successor decision')
        processed.update(before)
        entry = dict(change=kind, before=before, after=after, evidence=ref)
        if kind == 'rename':
            uid = before[0]
            require(previous[uid]['sense']['label'] != current[uid]['sense']['label'],
                    'unchanged name')
        else:
            # Forward edges can only enter newly allocated identities.
            require(set(before).isdisjoint(current) and set(after).isdisjoint(previous)
                    and created.isdisjoint(after), 'reused endpoint or cycle')
            created.update(after)
            for uid in before:
                old = previous[uid]
                current[uid] = dict(old, state='retired', history=old['history'] + [entry])
        for uid in after:
            current[uid]['history'] = current[uid]['history'] + [entry]

    for uid, old in previous.items():
        if old['state'] == 'retired':
            current[uid] = old
        elif uid not in processed:
            require(uid in current and current[uid]['sense']['label'] == old['sense']['label'],
                    'undocumented disappearance or rename')
    return current


def replay(reports):
    state, editions = {}, set()
    previous = previous_time = outside = None
    for path, digest in reports:
        report, claims = _load_snapshot(path, digest)
        edition = report['dataset_version']
        require(edition not in editions, 'duplicate edition')
        stamp = report['evaluated_at']
        if previous is None:
            outside = report.get('previous_report')
        else:
            linked = 'previous_report' in report
            if linked:
                require(report['previous_report'] == previous, 'previous_report mismatch')
            require(stamp > previous_time or (stamp == previous_time and linked),
                    'reports must be in chronological order')
        previous = dict(path=f"sces/releases/{report['release']}/qualification.json", sha256=digest)
        require(previous != outside, 'previous_report points forward')
        previous_time = stamp
        editions.add(edition)
        state = transition(state, edition, claims)
    return state


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', nargs=2, action='append', required=True, metavar=('PATH', 'SHA256'))
    parser.add_argument('--id')
    args = parser.parse_args()
    view = replay((Path(path), digest) for path, digest in args.report)
    print(json.dumps(view[args.id] if args.id else view, indent=2))
