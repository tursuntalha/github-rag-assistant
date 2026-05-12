from __future__ import annotations

import ast
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


CODE_EXTENSIONS = {".py"}
DOC_EXTENSIONS = {".md", ".rst", ".txt"}
DEFAULT_IGNORE_DIRS = {
    ".git",
    ".hg",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    "examples",
    "node_modules",
    "site-packages",
    "tests",
    "vectordb",
}


@dataclass(frozen=True)
class Chunk:
    id: str
    content: str
    metadata: dict[str, str | int | float | bool | None]


def build_ignore_dirs(include_tests: bool = False, include_examples: bool = False) -> set[str]:
    ignore = set(DEFAULT_IGNORE_DIRS)
    if include_tests:
        ignore.discard("tests")
    if include_examples:
        ignore.discard("examples")
    return ignore


def iter_supported_files(repo_path: Path, ignore_dirs: set[str] | None = None) -> Iterable[Path]:
    ignore = DEFAULT_IGNORE_DIRS if ignore_dirs is None else ignore_dirs

    for path in repo_path.rglob("*"):
        if not path.is_file():
            continue
        if any(part in ignore for part in path.parts):
            continue
        if path.suffix.lower() in CODE_EXTENSIONS | DOC_EXTENSIONS:
            yield path


def chunk_repository(
    repo_path: Path,
    repo_name: str | None = None,
    ignore_dirs: set[str] | None = None,
) -> list[Chunk]:
    repo_path = repo_path.resolve()
    repo = repo_name or repo_path.name
    chunks: list[Chunk] = []

    for file_path in iter_supported_files(repo_path, ignore_dirs=ignore_dirs):
        if file_path.suffix.lower() in CODE_EXTENSIONS:
            chunks.extend(chunk_python_file(file_path, repo_path, repo))
        elif file_path.suffix.lower() in DOC_EXTENSIONS:
            chunks.extend(chunk_document_file(file_path, repo_path, repo))

    return chunks


def chunk_python_file(file_path: Path, repo_path: Path, repo_name: str) -> list[Chunk]:
    text = _read_text(file_path)
    rel_path = file_path.relative_to(repo_path).as_posix()
    lines = text.splitlines()

    try:
        tree = ast.parse(text)
    except SyntaxError:
        return _split_long_chunk(
            text,
            repo_name,
            rel_path,
            language="python",
            chunk_type="code",
            symbol=file_path.stem,
            symbol_type="module",
            start_line=1,
        )

    chunks: list[Chunk] = []
    chunks.extend(_chunk_module_level(tree.body, lines, repo_name, rel_path))

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            chunks.extend(_chunk_ast_node(node, lines, repo_name, rel_path, "class"))

            for child in node.body:
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                    method_symbol = f"{node.name}.{child.name}"
                    chunks.extend(
                        _chunk_ast_node(
                            child,
                            lines,
                            repo_name,
                            rel_path,
                            "method",
                            symbol_override=method_symbol,
                        )
                    )
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            chunks.extend(_chunk_ast_node(node, lines, repo_name, rel_path, "function"))

    if chunks:
        return chunks

    return _split_long_chunk(
        text,
        repo_name,
        rel_path,
        language="python",
        chunk_type="code",
        symbol=file_path.stem,
        symbol_type="module",
        start_line=1,
    )


def chunk_document_file(file_path: Path, repo_path: Path, repo_name: str) -> list[Chunk]:
    text = _read_text(file_path)
    rel_path = file_path.relative_to(repo_path).as_posix()
    sections = _split_document_sections(text)
    chunks: list[Chunk] = []

    for title, start_line, content in sections:
        chunks.extend(
            _split_long_chunk(
                content,
                repo_name,
                rel_path,
                language=file_path.suffix.lower().lstrip(".") or "text",
                chunk_type="doc",
                symbol=title or file_path.name,
                symbol_type="section",
                start_line=start_line,
            )
        )

    return chunks


def _chunk_ast_node(
    node: ast.AST,
    lines: list[str],
    repo_name: str,
    rel_path: str,
    symbol_type: str,
    symbol_override: str | None = None,
) -> list[Chunk]:
    start_line = _node_start_line(node)
    end_line = getattr(node, "end_lineno", start_line)
    symbol = symbol_override or getattr(node, "name", "<unknown>")
    content = "\n".join(lines[start_line - 1 : end_line]).strip()

    return _split_long_chunk(
        content,
        repo_name,
        rel_path,
        language="python",
        chunk_type="code",
        symbol=symbol,
        symbol_type=symbol_type,
        start_line=start_line,
    )


def _chunk_module_level(
    body: list[ast.stmt],
    lines: list[str],
    repo_name: str,
    rel_path: str,
) -> list[Chunk]:
    symbol_nodes = [node for node in body if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)]
    if not symbol_nodes:
        return []

    chunks: list[Chunk] = []
    first_symbol_start = min(_node_start_line(node) for node in symbol_nodes)
    preamble = "\n".join(lines[: first_symbol_start - 1]).strip()
    if preamble:
        chunks.extend(
            _split_long_chunk(
                preamble,
                repo_name,
                rel_path,
                language="python",
                chunk_type="code",
                symbol="module_preamble",
                symbol_type="module_preamble",
                start_line=1,
            )
        )

    groups: list[tuple[int, int]] = []
    current_start: int | None = None
    current_end: int | None = None

    for node in body:
        if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue

        start = _node_start_line(node)
        end = getattr(node, "end_lineno", start)
        if start < first_symbol_start:
            continue

        if current_start is None or current_end is None:
            current_start = start
            current_end = end
        elif start <= current_end + 2:
            current_end = max(current_end, end)
        else:
            groups.append((current_start, current_end))
            current_start = start
            current_end = end

    if current_start is not None and current_end is not None:
        groups.append((current_start, current_end))

    for index, (start, end) in enumerate(groups, start=1):
        content = "\n".join(lines[start - 1 : end]).strip()
        chunks.extend(
            _split_long_chunk(
                content,
                repo_name,
                rel_path,
                language="python",
                chunk_type="code",
                symbol=f"module_body#{index}",
                symbol_type="module_body",
                start_line=start,
            )
        )

    return chunks


def _node_start_line(node: ast.AST) -> int:
    start_line = getattr(node, "lineno", 1)
    decorators = getattr(node, "decorator_list", None)
    if decorators:
        start_line = min(getattr(decorator, "lineno", start_line) for decorator in decorators)
    return start_line


def _split_document_sections(text: str) -> list[tuple[str, int, str]]:
    lines = text.splitlines()
    heading_re = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
    rst_underline_re = re.compile(r"^[=\-~`^\"'#*+]{3,}\s*$")
    sections: list[tuple[str, int, list[str]]] = []
    current_title = "Document"
    current_start = 1
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_lines
        content = "\n".join(current_lines).strip()
        if content:
            sections.append((current_title, current_start, current_lines))
        current_lines = []

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        md_match = heading_re.match(line)
        is_rst_heading = (
            idx + 1 < len(lines)
            and line.strip()
            and rst_underline_re.match(lines[idx + 1].strip()) is not None
        )

        if md_match:
            flush()
            current_title = md_match.group(2).strip()
            current_start = idx + 1
        elif is_rst_heading:
            flush()
            current_title = line.strip()
            current_start = idx + 1

        current_lines.append(line)
        idx += 1

    flush()

    if not sections and text.strip():
        return [("Document", 1, text.strip())]

    return [(title, start, "\n".join(section_lines).strip()) for title, start, section_lines in sections]


def _split_long_chunk(
    content: str,
    repo_name: str,
    rel_path: str,
    language: str,
    chunk_type: str,
    symbol: str,
    symbol_type: str,
    start_line: int,
    max_chars: int = 3_000,
    overlap_lines: int = 4,
) -> list[Chunk]:
    content = content.strip()
    if not content:
        return []

    lines = content.splitlines()
    pieces: list[tuple[int, str]] = []

    if len(content) <= max_chars:
        pieces.append((start_line, content))
    else:
        cursor = 0
        while cursor < len(lines):
            piece_lines: list[str] = []
            piece_start = cursor
            size = 0

            while cursor < len(lines) and size + len(lines[cursor]) + 1 <= max_chars:
                piece_lines.append(lines[cursor])
                size += len(lines[cursor]) + 1
                cursor += 1

            if not piece_lines:
                piece_lines.append(lines[cursor])
                cursor += 1

            pieces.append((start_line + piece_start, "\n".join(piece_lines).strip()))
            if cursor >= len(lines):
                break
            cursor = max(cursor - overlap_lines, piece_start + 1)

    chunks: list[Chunk] = []
    for index, (piece_start_line, piece_content) in enumerate(pieces):
        piece_end_line = piece_start_line + max(0, len(piece_content.splitlines()) - 1)
        chunk_symbol = symbol if len(pieces) == 1 else f"{symbol}#part{index + 1}"
        metadata: dict[str, str | int | float | bool | None] = {
            "repo": repo_name,
            "path": rel_path,
            "start_line": piece_start_line,
            "end_line": piece_end_line,
            "language": language,
            "chunk_type": chunk_type,
            "symbol": chunk_symbol,
            "symbol_type": symbol_type,
        }
        chunks.append(
            Chunk(
                id=_stable_id(repo_name, rel_path, chunk_symbol, piece_start_line, piece_end_line),
                content=_format_for_retrieval(piece_content, metadata),
                metadata=metadata,
            )
        )

    return chunks


def _format_for_retrieval(content: str, metadata: dict[str, str | int | float | bool | None]) -> str:
    return (
        f"Repository: {metadata['repo']}\n"
        f"Path: {metadata['path']}:{metadata['start_line']}\n"
        f"Symbol: {metadata['symbol']} ({metadata['symbol_type']})\n\n"
        f"{content}"
    )


def _stable_id(repo_name: str, rel_path: str, symbol: str, start_line: int, end_line: int) -> str:
    raw = f"{repo_name}:{rel_path}:{symbol}:{start_line}:{end_line}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _read_text(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8", errors="ignore")
