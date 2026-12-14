from curl_cffi import get
from rich import print
from rich.markup import escape
from collections.abc import Callable
import bs4
from pathlib import Path
from pydantic import HttpUrl
from shrape.classes import Token

def download_file(
    base: str,
    process: Callable[[bs4.element.PageElement], tuple[str, Path, str]],
    file: bs4.element.PageElement,
    url: HttpUrl,
    path: Path,
    token: Token,
) -> None:
    href, hashed_name, _ = process(file)
    location = path / hashed_name
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
            " like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Referer": str(url),
        "X-Requested-With": "XMLHttpRequest",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Dest": "empty",
    }

    img_response = get(
        base + href,
        impersonate="chrome",
        timeout=None,
        cookies=token.cookies,
        headers=headers,
    )

    with open(location, "wb") as file:
        file.write(img_response.content)

    print(f"[green]Downloaded {escape(location.name)}[/green]")



