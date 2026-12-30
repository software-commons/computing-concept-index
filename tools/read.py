"""Read-only sample client. Install Commons Engine separately."""
import argparse
import json
from pathlib import Path

from commons_engine import DataError, Engine, VERSION, parse


def open_edition(path, edition, digest=None):
    engine = Engine.open(path, sha256=digest)
    identity = engine.identity
    if (identity['dataset'], identity['edition'], VERSION) != ('computing-concept-index', edition, '1.1.1'):
        raise DataError('incompatible edition or interpreter')
    return engine


def resolve(engine, name, sense=None):
    if not isinstance(name, str) or not name.strip():
        raise DataError('lookup name must be a nonblank string')
    if sense is not None and (not isinstance(sense, str) or not sense.strip()):
        raise DataError('lookup sense must be a nonblank string')
    if sense is not None:
        result = engine.run('resolve', term=name.casefold(), sense=sense)
        # Only surface contexts actually selected by the interpreter.
        if result['status'] in ('unqualified', 'qualified') and 'bindings' in engine.describe()['fields']:
            result['contexts'] = {}
            for uid in result['value']['matched']:
                row = engine.run('inspect', id=uid)['value']
                contexts = (parse(raw.encode()) for raw in row['facts']['bindings']['value'])
                result['contexts'][uid] = [c for c in contexts if c['claim'] == sense]
        return result
    try:
        return engine.run('inspect', id=name)
    except DataError as error:
        if 'ambiguous identifier' not in str(error):
            raise
        matches = engine.run('search', query=name)
        alternatives = []
        for uid in matches['value']:
            result = engine.run('inspect', id=uid)
            if name.casefold() in result['value']['facts']['keys']['value']:
                alternatives.append(result)
        return {'status': 'ambiguous', 'alternatives': alternatives}


def demo(engine):
    lexical = resolve(engine, 'Static scope')['value']['id']
    profiles = [{'language': 'Synthetic A', 'scope': lexical, 'binding': 'after initializer'},
                {'language': 'Synthetic B', 'scope': lexical, 'binding': 'at block entry'}]
    contrasts = {'Capability': ('Concurrency', 'Concurrent pipeline'),
                 'Failure': ('Exception handling', 'Exception propagation'),
                 'Runtime': ('Evaluation order', 'Evaluation strategy'),
                 'Software Atlas': ('Lexical scope', 'Lifetime')}
    return {'profiles': profiles, 'consumers': {
        name: engine.run('compare', left=a, right=b) for name, (a, b) in contrasts.items()}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('package', type=Path)
    parser.add_argument('operation', nargs='?', default='describe')
    parser.add_argument('inputs', nargs='?', default='{}')
    parser.add_argument('--edition', default='1.0.1')
    parser.add_argument('--sha256')
    args = parser.parse_args()
    try:
        reader = open_edition(args.package, args.edition, args.sha256)
        inputs = parse(args.inputs.encode())
        if not isinstance(inputs, dict):
            raise DataError('inputs must be a JSON object')
        if args.operation in ('describe', 'demo') and inputs:
            raise DataError(f'{args.operation} takes no inputs')
        if args.operation == 'lookup' and 'sense' in inputs and inputs['sense'] is None:
            raise DataError('lookup sense must be a nonblank string')
        if args.operation == 'describe':
            result = reader.describe()
        elif args.operation == 'demo':
            result = demo(reader)
        elif args.operation == 'lookup':
            result = resolve(reader, **inputs)
        else:
            result = reader.run(args.operation, **inputs)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (DataError, TypeError, OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
