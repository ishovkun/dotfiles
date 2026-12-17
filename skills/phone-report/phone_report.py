#!/usr/bin/env python3
"""Turn a Markdown file into one self-contained HTML page and send it to
Igor's Telegram through the bot Bridge already uses.

    phone_report.py NOTES.md [--title T] [--toc] [--to auto|general] [--out PAGE.html] [--no-send]
    phone_report.py PAGE.html            (an existing HTML file is sent as is)

Images, CSS and math are embedded, so the page opens on the phone with no
network. The bot token is read from Bridge's Telegram config and passed to
curl on stdin; it never appears in argv or output.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, NoReturn

HERE = Path(__file__).resolve().parent
CSS = HERE / "page.css"
CONFIG = Path.home() / ".claude/telegram_chat/config.json"
BRIDGE = Path.home() / "Library/Application Support/Bridge"
TG_HOST = "api.telegram.org"
DOC_LIMIT = 50 << 20  # Bot API upload limit for documents


def die(msg: str) -> NoReturn:
    print(f"phone-report: {msg}", file=sys.stderr)
    sys.exit(1)


def title_of(md: Path, text: str) -> str:
    m = re.search(r"^#\s+(.+?)\s*#*\s*$", text, re.M)
    return m.group(1).strip() if m else md.stem.replace("_", " ").replace("-", " ")


def build(md: Path, out: Path, title: str | None, toc: bool) -> None:
    if not shutil.which("pandoc"):
        die("pandoc is not installed (brew install pandoc)")
    text = md.read_text(encoding="utf-8")
    cmd = [
        "pandoc", str(md), "-f", "markdown+emoji+autolink_bare_uris", "-t", "html5",
        "-s", "--embed-resources", "--mathml", "--css", str(CSS),
        "--resource-path", f"{md.parent}{os.pathsep}.",
        "--metadata", f"pagetitle={title or title_of(md, text)}",
        "-o", str(out),
    ]
    if toc:
        cmd.append("--toc")
    run = subprocess.run(cmd, capture_output=True, text=True)
    if run.returncode:
        die("pandoc failed:\n" + run.stderr.strip())
    for line in run.stderr.splitlines():
        # A missing image is the usual mistake; surface it instead of a broken page.
        if "Could not fetch" in line or "not found" in line.lower():
            die("pandoc could not embed a resource: " + line.strip())


def own_topic(state: dict[str, Any]) -> int | None:
    """The Telegram topic of the agent running this script, if connected."""
    try:
        code = subprocess.run(["bridge-mail", "id"], capture_output=True, text=True, timeout=10).stdout.strip()
        chats = json.loads((BRIDGE / "chats.json").read_text())
        entry = chats["codes"][f"{int(code):03d}"]["entry"]
    except Exception:
        return None
    topic = state.get("topics", {}).get(entry)
    if topic and topic.get("connected") and topic.get("thread"):
        return int(topic["thread"])
    return None


def curl_base(iface: str) -> list[str]:
    return ["curl", "-sS", "--fail-with-body", "--interface", iface, "-m", "120"]


def resolve(net: dict[str, Any]) -> str:
    """Resolve api.telegram.org over DNS-over-HTTPS on the physical interface
    (the VPN blocks Telegram's routes and DNS), falling back to a fixed IP."""
    doh = net.get("doh_url") or "https://cloudflare-dns.com/dns-query"
    host = re.sub(r"^https?://([^/]+).*$", r"\1", doh)
    attempts = [[]]
    if net.get("doh_ip_fallback"):
        attempts.append(["--resolve", f"{host}:443:{net['doh_ip_fallback']}"])
    for extra in attempts:
        r = subprocess.run(curl_base(net["interface"]) + ["-m", "8", *extra, "-H", "accept: application/dns-json",
                                                          f"{doh}?name={TG_HOST}&type=A"],
                           capture_output=True, text=True)
        try:
            ips = [a["data"] for a in json.loads(r.stdout).get("Answer", []) if a.get("type") == 1]
        except Exception:
            ips = []
        if ips:
            return ips[0]
    if net.get("tg_ip_fallback"):
        return net["tg_ip_fallback"]
    die("cannot resolve api.telegram.org")


def send(page: Path, caption: str, to: str) -> str:
    try:
        cfg = json.loads(CONFIG.read_text())
        token, chat = cfg["telegram"]["token"], cfg["telegram"]["chat_id"]
        net = cfg.get("network") or {}
    except Exception as e:
        die(f"cannot read Bridge Telegram config {CONFIG}: {type(e).__name__}")
    if not net.get("interface"):
        die("Telegram config has no network.interface")
    size = page.stat().st_size
    if size > DOC_LIMIT:
        die(f"{page.name} is {size >> 20} MB; Telegram bots can send at most 50 MB")
    thread = None
    if to == "auto":
        try:
            thread = own_topic(json.loads((BRIDGE / "tg/state.json").read_text()))
        except Exception:
            thread = None
    ip = resolve(net)
    form = ["--form-string", f"chat_id={chat}", "-F", f"document=@{page};type=text/html;filename={page.name}"]
    if thread:
        form += ["--form-string", f"message_thread_id={thread}"]
    if caption:
        form += ["--form-string", f"caption={caption[:1024]}"]
    cmd = curl_base(net["interface"]) + ["--resolve", f"{TG_HOST}:443:{ip}", "-K", "-", *form]
    r = subprocess.run(cmd, input=f'url = "https://{TG_HOST}/bot{token}/sendDocument"\n',
                       capture_output=True, text=True)
    out = (r.stdout or "").replace(token, "<token>")
    try:
        ok = json.loads(out).get("ok")
    except Exception:
        ok = False
    if r.returncode or not ok:
        die(f"Telegram refused the upload: {out.strip()[:300] or r.stderr.replace(token, '<token>').strip()[:300]}")
    where = f"this agent's topic ({thread})" if thread else "the General topic"
    return f"sent {page.name} ({size / 1024:.0f} KB) to {where}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--title", help="page title (default: first '# ' heading, else file name)")
    ap.add_argument("--toc", action="store_true", help="add a table of contents")
    ap.add_argument("--caption", default="", help="Telegram caption under the file")
    ap.add_argument("--to", choices=["auto", "general"], default="auto",
                    help="auto: this agent's connected topic, else General")
    ap.add_argument("--out", type=Path, help="where to keep the HTML (default: a temp dir)")
    ap.add_argument("--no-send", action="store_true", help="build only, print the path")
    a = ap.parse_args()
    src = a.file.expanduser().resolve()
    if not src.is_file():
        die(f"no such file: {a.file}")
    if src.suffix.lower() in (".html", ".htm"):
        page = src
    else:
        out = a.out.expanduser().resolve() if a.out else Path(tempfile.mkdtemp(prefix="phone-report-")) / (src.stem + ".html")
        build(src, out, a.title, a.toc)
        page = out
    if a.no_send:
        print(page)
        return
    print(send(page, a.caption, a.to))
    print(page)


if __name__ == "__main__":
    main()
