"""Build the visible file tree from one mounted space and its exported functions."""

import inspect
import json
from pathlib import Path


class Environment:
    def __init__(self, plugin):
        root = getattr(plugin, "ONTOLOGY", Path(plugin.__file__).parent / "ontology")
        self.files = {}
        self.functions = {}
        self._mount(root, "ontology", {".json", ".md"})
        if not self.files:
            raise ValueError("Empty ontology")
        self.has_project = hasattr(plugin, "PROJECT")
        if self.has_project:
            roots = plugin.PROJECT
            for directory in roots if isinstance(roots, tuple) else (roots,):
                self._mount(directory, "project", {".md", ".js", ".ts", ".json"})
        for func in plugin.EXPORTS:
            name = func.__name__
            doc = inspect.getdoc(func)
            if not doc or name in self.functions:
                raise ValueError(name)
            self.functions[name] = func
            self.files[f"api/{name}.md"] = (
                f"api.{name}{inspect.signature(func)} — {doc}"
            )

    def _mount(self, root, prefix, extensions):
        root = root.resolve()
        for path in sorted(root.rglob("*")):
            if (
                path.suffix in extensions
                and path.is_file()
                and path.resolve().is_relative_to(root)
            ):
                key = f"{prefix}/{path.relative_to(root).as_posix()}"
                if key in self.files:
                    raise ValueError(f"Duplicate mounted file: {key}")
                self.files[key] = path

    def ls(self, prefix=""):
        return [p for p in self.files if p.startswith(prefix.strip("/"))]

    def prompt_index(self):
        """Give each public root a bounded listing without reading any records."""
        roots = []
        examples = []
        groups = []
        for root in ("ontology", "api", "project"):
            paths = self.ls(root + "/")
            if not paths:
                continue
            roots.append(root + "/")
            if root == "project":
                continue  # Discover optional guides and helpers on demand.
            names = {}
            for path in paths:
                name, slash, _ = path.split("/", 1)[1].partition("/")
                names[name + slash] = None
            listing = ", ".join(names)
            if len(listing) > 300 or not listing.isprintable():
                groups.append(f"ls('{root}/')")
                continue
            groups.append(f"{root}/{{{listing}}}")
            if len(paths[0]) <= 100 and paths[0].isprintable():
                examples.append(f"read({paths[0]!r})")

        if len(roots) == 1:
            hint = "Root folder " + roots[0] + "."
        else:
            folders = ", ".join(roots[:-1]) + " and " + roots[-1]
            hint = f"The root folders {folders} are siblings."
        if examples:
            hint += (
                " Use these exact paths in read(), e.g. " + ", ".join(examples) + "."
            )
        return hint + " Root file index: " + " ".join(groups)

    def _text(self, key):
        source = self.files[key]
        return (
            source.read_text(encoding="utf-8") if isinstance(source, Path) else source
        )

    def read(self, path):
        key = path.strip("/")
        if key not in self.files:
            raise ValueError("파일 없음. ls()로 경로를 확인하세요.")
        text = self._text(key)
        return json.loads(text) if key.endswith(".json") else text

    def grep(self, query, prefix=""):
        # Literal matches, best coverage first. JSON records occupy one line each.
        words = set(query.casefold().split())
        hits = []
        for path in self.ls(prefix):
            for i, line in enumerate(self._text(path).splitlines(), 1):
                haystack = f"{path} {line}".casefold()
                score = sum(w in haystack for w in words)
                if score or not words:
                    hits.append((score, f"{path}:{i} {line.strip()}"))
        return [s for _, s in sorted(hits, key=lambda item: -item[0])]

    def invoke(self, name, args):
        builtins = {"ls": self.ls, "read": self.read, "grep": self.grep}
        if name in builtins:
            return builtins[name](*args)
        if name.startswith("api.") and name[4:] in self.functions:
            return self.functions[name[4:]](*args)
        raise ValueError("Unknown function")
