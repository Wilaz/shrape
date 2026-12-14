import bs4
from pydantic import HttpUrl
from rtoml import load, dump
from pickledb import PickleDB
from shrape.classes import Thread, Token
from shrape.utility import get_thread_by_url, STORAGE, THREADS
from typing import Any
from patchright.sync_api import sync_playwright
from curl_cffi import get


def get_threads() -> list[Thread]:
    return [Thread.from_dict(thread) for thread in load(THREADS)["keyed"]]


def dump_threads(new_threads: list[Thread]) -> None:
    data = load(THREADS)
    threads: list[Thread] = []
    result: dict[str, list[dict[str, Thread]]] = {"keyed": [], "locked": []}

    if "keyed" in data:
        threads.extend(
            [Thread.from_dict(thread, slid=False) for thread in data["keyed"]]
        )

    if "locked" in data:
        threads.extend(
            [Thread.from_dict(thread, slid=True) for thread in data["locked"]]
        )

    for thread in new_threads:
        try:
            threads.remove(get_thread_by_url(thread.url, threads))
        except ValueError:
            pass
        threads.append(thread)

    for thread in threads:
        if thread.slid:
            result["locked"].append(thread.to_dict())
        else:
            result["keyed"].append(thread.to_dict())

    _ = dump(
        {key: value for key, value in result.items() if value not in [[]]},
        THREADS,
    )


def get_token(name: str) -> Token | None:
    with PickleDB(STORAGE) as db:
        try:
            return Token.from_dict(db.get(name))
        except TypeError:
            return None


def dump_token(name: str, url: HttpUrl) -> None:
    with PickleDB(STORAGE) as db:
        db.set(name, generate_token(url).to_dict())


def generate_token(url: HttpUrl) -> Token:
    browser_path: str = None
    with PickleDB(STORAGE) as db:
        browser_path = db.get("browser_path")
        if browser_path is None:
            browser_path = str(input("Enter the path to Chromium: "))
            db.set("browser_path", browser_path)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=browser_path,
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--ignore-gpu-blocklist=false",
            ],
        )
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            device_scale_factor=1,
        )
        page = context.new_page()
        page.goto(str(url))
        input("Press enter once capcha is solved...")
        playwright_cookies = context.cookies()
        headers: dict[str, Any] = {"User-Agent": page.evaluate("navigator.userAgent")}
        cookies = {cookie["name"]: cookie["value"] for cookie in playwright_cookies}
        browser.close()

    return Token(cookies, headers)


def process_token(name: str, url: HttpUrl, block_names: list[str]) -> tuple[Token, Any]:
    token: Token = get_token(name)
    contents = None

    if not hasattr(token, "cookies") or not hasattr(token, "headers"):
        dump_token(name, url)
        token = get_token(name)

    while True:
        contents = bs4.BeautifulSoup(
            get(
                str(url),
                impersonate="chrome",
                cookies=token.cookies,
                headers=token.headers,
            ).text,
            "html.parser",
        )

        assert contents.title
        if contents.title.string in block_names:
            dump_token(name, url)
        else:
            break

    return token, contents
