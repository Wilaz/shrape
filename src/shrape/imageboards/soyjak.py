import os
import bs4

from pathlib import Path
from questionary import confirm
from rich import print
from pickledb import PickleDB
from concurrent.futures import ThreadPoolExecutor, as_completed
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TimeRemainingColumn,
    TextColumn,
)
from shrape.classes import Thread
from shrape.utility import print_info, dump_html
from shrape.db import process_token
from shrape.downloader import download_file


SLID = "404 - Not found"
BASE = "https://soyjak.st"
CAPTCHA = "Just a moment..."
WORKERS = 2
NAME = "soyjak.st"


def process(file) -> tuple[str, Path, str]:
    block: str = file.find("a", class_="filename-download-link")
    hashed_name = Path(
        f"{file.find('span', attrs={'class': 'filehash'}).getText()}.{block.get('href').split('.')[-1]}"
    )

    return block.get("href"), hashed_name, block.get("download")


def download(thread: Thread, unattended: bool) -> Thread:
    url = thread.url
    assert url.path

    board = url.path.split("/")[1]
    id = url.path.split("/")[3].split(".")[0]
    path: Path = Path(f"./out/[{board}] ({id})/")

    manifest = PickleDB(path / "manifest.json").load()

    token, contents = process_token(NAME, url, [CAPTCHA])

    if contents.title.string == SLID:
        print(f"Thread #{id} on board '{board}' has slid")
        if unattended:
            thread.slid = True
            return thread
        if confirm("Do you want to move it to locked?").ask():
            thread.slid = True
            return thread

    filelist: bs4.ResultSet[bs4.element.PageElement | bs4.Tag] = contents(
        class_="fileinfo"
    )

    existing: int = 0
    new_dupes: int = 0
    old_dupes: int = 0
    files: list[bs4.element.PageElement] = []
    locations: list[Path] = []

    # Dupe check
    for file in filelist:
        href, hashed_name, name = process(file)
        assert name

        manifest.set(href.split("/")[3], (name, str(hashed_name)))

        location = path / hashed_name

        if os.path.exists(location):
            if location in locations:
                old_dupes += 1
            else:
                locations.append(location)
                existing += 1
        else:
            if location in locations:
                new_dupes += 1
            else:
                locations.append(location)
                files.append(file)

    file_count = len(files)

    print_info("Soyjak Party", id, board, file_count, new_dupes, old_dupes, existing)

    if not unattended:
        if not confirm("Do you want to continue?").ask():
            return thread

    if not os.path.exists(path):
        os.makedirs(path)

    manifest.save()
    dump_html(path, contents)

    if file_count > 0:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeRemainingColumn(),
        ) as progress:
            task = progress.add_task("[cyan]Downloading images...", total=file_count)

            with ThreadPoolExecutor(max_workers=WORKERS) as executor:
                futures = {
                    executor.submit(
                        download_file, BASE, process, file, url, path, token
                    )
                    for file in files
                }

                for future in as_completed(futures):
                    try:
                        future.result()  # Will raise exceptions if any occurred inside download_file
                    except Exception as exc:
                        print(f"Task generated an exception: {exc}")
                    finally:
                        progress.advance(task)

    thread.update(
        subject.getText() if (subject := contents.find(class_="subject")) else None
    )

    print()

    return thread
