"""Read literal SQLite compatibility checks without importing the target."""

import argparse
import ast
import json
from dataclasses import asdict, dataclass
from pathlib import Path


def version(literal):
    if not isinstance(literal, ast.Tuple) or len(literal.elts) not in (2, 3):
        raise ValueError("Expected a two- or three-part SQLite version")
    if any(
        not isinstance(v, ast.Constant) or type(v.value) is not int or v.value < 0
        for v in literal.elts
    ):
        raise ValueError("Version components must be nonnegative integers")
    return tuple(v.value for v in literal.elts)


def triple(v):
    return (*v, 0) if len(v) == 2 else v


@dataclass(frozen=True)
class Guard:
    path: str
    line: int
    expression: str
    threshold: tuple[int, ...]
    modern: bool

    def obsolete(self, floor):
        return triple(floor) >= triple(self.threshold)


def extract(source, path):
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Compare) or ast.unparse(node.left) not in {
            "Database.sqlite_version_info",
            "sqlite3.sqlite_version_info",
        }:
            continue
        if len(node.ops) != 1 or not isinstance(node.ops[0], (ast.Lt, ast.GtE)):
            raise ValueError(f"Unsupported version check at {path}:{node.lineno}")
        yield Guard(
            str(path),
            node.lineno,
            ast.unparse(node),
            version(node.comparators[0]),
            isinstance(node.ops[0], ast.GtE),
        )


def scan(root):
    backend = root / "django/db/backends/sqlite3"
    module = ast.parse((backend / "features.py").read_text())
    floors = [
        version(n.value)
        for cls in module.body
        if isinstance(cls, ast.ClassDef) and cls.name == "DatabaseFeatures"
        for n in cls.body
        if isinstance(n, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "minimum_database_version"
            for t in n.targets
        )
    ]
    if len(floors) != 1:
        raise ValueError("Need exactly one minimum_database_version")
    rules = [
        g
        for file in sorted(backend.glob("*.py"))
        for g in extract(file.read_text(), file.relative_to(root))
    ]
    return floors[0], rules


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    floor, rules = scan(args.checkout)
    print(
        json.dumps(
            {
                "minimum": floor,
                "guards": [
                    {**asdict(g), "below_floor_only": g.obsolete(floor)} for g in rules
                ],
            },
            indent=2,
        )
    )
