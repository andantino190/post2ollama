import argparse
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

import requests

DEFAULT_API_URL = os.environ.get(
    "POST2OLLAMA_API_URL", "http://localhost:11434/api/generate"
)


def ask(model: str, prompt: str, api_url: str = DEFAULT_API_URL) -> str:
    try:
        response = requests.post(
            api_url,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "keep_alive": "5m",
            },
            timeout=300,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise RuntimeError(f"Ollama API request failed ({api_url}): {exc}") from exc

    answer = payload.get("response") if isinstance(payload, dict) else None
    if not isinstance(answer, str):
        raise RuntimeError("Ollama API response did not contain a string 'response'.")
    return answer


def choose_files(input_dir: Path) -> list[Path]:
    if not input_dir.is_dir():
        raise ValueError(f"Input directory does not exist: {input_dir}")
    return sorted(
        (
            path
            for extension in ("*.txt", "*.md")
            for path in input_dir.glob(extension)
            if path.is_file()
        ),
        key=lambda path: path.name,
    )


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise RuntimeError(f"Could not read {path}: {exc}") from exc


def _write_text(path: Path, text: str) -> None:
    try:
        path.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"Could not write {path}: {exc}") from exc


def _prepare_output_dir(output_dir: Path) -> None:
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise RuntimeError(
            f"Could not create output directory {output_dir}: {exc}"
        ) from exc


def _input_files(args: argparse.Namespace) -> list[Path]:
    files = choose_files(args.input_dir)
    if args.input_file is not None:
        if not args.input_file.is_file():
            raise ValueError(f"Input file does not exist: {args.input_file}")
        if args.input_file not in files:
            files.append(args.input_file)
    if not files:
        raise ValueError(
            f"No .txt or .md files found in {args.input_dir}; "
            "provide --input-file or add files to the directory."
        )
    return files


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _process_files(args: argparse.Namespace, suffix: str) -> None:
    files = _input_files(args)
    _prepare_output_dir(args.output_dir)
    for file in files:
        result = ask(args.model, _read_text(file), args.api_url)
        output_file = args.output_dir / f"{file.stem}_{_timestamp()}_{suffix}.md"
        _write_text(output_file, result)
        print(f"done: {file.name} -> {output_file}")


def _en2ja(args: argparse.Namespace) -> None:
    _process_files(args, "en2ja")


def _ja2en(args: argparse.Namespace) -> None:
    _process_files(args, "ja2en")


def _check(args: argparse.Namespace) -> None:
    _process_files(args, "check")


def _summarize(args: argparse.Namespace) -> None:
    _process_files(args, "summary")


def _write(args: argparse.Namespace) -> None:
    prompts = _read_text(args.input_file).splitlines()
    if args.prompt is not None:
        prompts.append(args.prompt)
    if not prompts:
        raise ValueError(f"No prompts found in {args.input_file}.")

    _prepare_output_dir(args.output_dir)
    for index, prompt in enumerate(prompts):
        output_file = args.output_dir / f"{index:03d}_{_timestamp()}_write.md"
        _write_text(output_file, ask(args.model, prompt, args.api_url))
        print(f"done: {output_file}")


def _add_api_options(parser: argparse.ArgumentParser, model: str) -> None:
    parser.add_argument(
        "--model", default=model, help=f"Ollama model (default: {model})"
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help=f"Ollama generate API URL (default: {DEFAULT_API_URL})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Directory for generated files (default: output)",
    )


def _add_file_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("input"),
        help="Directory containing .txt and .md files (default: input)",
    )
    parser.add_argument(
        "--input-file",
        type=Path,
        help="Also process this file in addition to files in --input-dir",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="post2ollama",
        description="Process writing files with models served by Ollama.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    en2ja_parser = commands.add_parser("en2ja", help="Translate English to Japanese")
    _add_api_options(en2ja_parser, "my-en2ja")
    _add_file_options(en2ja_parser)
    en2ja_parser.set_defaults(handler=_en2ja)

    ja2en_parser = commands.add_parser("ja2en", help="Translate Japanese to English")
    _add_api_options(ja2en_parser, "my-ja2en")
    _add_file_options(ja2en_parser)
    ja2en_parser.set_defaults(handler=_ja2en)

    check_parser = commands.add_parser("check", help="Proofread input files")
    _add_api_options(check_parser, "my-checker")
    _add_file_options(check_parser)
    check_parser.set_defaults(handler=_check)

    summarize_parser = commands.add_parser(
        "summarize", aliases=["summerize"], help="Summarize input files"
    )
    _add_api_options(summarize_parser, "my-summarizer")
    _add_file_options(summarize_parser)
    summarize_parser.set_defaults(handler=_summarize)

    write_parser = commands.add_parser("write", help="Generate text from prompts")
    _add_api_options(write_parser, "my-novelist")
    write_parser.add_argument(
        "--input-file",
        type=Path,
        required=True,
        help="Text file with one prompt per line",
    )
    write_parser.add_argument(
        "--prompt",
        help="Append one additional prompt after the prompts in --input-file",
    )
    write_parser.set_defaults(handler=_write)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.handler(args)
    except (RuntimeError, ValueError) as exc:
        parser.error(str(exc))
    return 0
