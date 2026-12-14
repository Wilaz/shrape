from pydantic import HttpUrl
from shrape.classes import Thread
from pathlib import Path
from rich.table import Table
from rich import print
from datetime import UTC, datetime


STORAGE = Path("./storage.json")
THREADS = Path("./threads.toml")


def get_thread_by_url(url: HttpUrl, thread_list: list[Thread]) -> Thread | None:
    for thread in thread_list:
        if thread.url == url:
            return thread
    return None


def print_info(
    site: str,
    id: str,
    board: str,
    new_files: int,
    new_dupes: int,
    old_dupes: int,
    existing: int,
) -> None:
    table = Table(title=f"{board}#{id} ({site})", show_header=False, box=None, width=48)
    table.add_column("Label")
    table.add_column("Value", justify="right")
    table.add_row("New files:", f"{new_files} ({new_dupes} duplicates)")
    table.add_row("Existing files:", f"{existing} ({old_dupes} duplicates)")

    print(table)


def dump_html(path: Path, contents):
    with open(
        path / f"dump {datetime.now(UTC).strftime('%Y-%m-%d_%H-%M-%S.txt')}.html",
        "w+",
        encoding="utf-8",
    ) as file:
        file.write(contents.prettify())
