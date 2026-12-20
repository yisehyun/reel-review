#!/usr/bin/env python3
"""예약 실행 전에 새 DM이 있는지 확인한다. 대화를 열지 않으므로 읽음으로 바뀌지 않는다.

작업 폴더에서 실행한다. 종료 코드 0은 할 일 있음, 1은 없음, 2는 확인 실패.
Aside 브라우저 전용이다.
"""
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path.cwd()
CONFIG = ROOT / "reel-review.config.yaml"
QUEUE = ROOT / "queue.md"
LOCK = ROOT / "runs" / ".running"
WARNED = ROOT / "runs" / ".warned"
LOCK_HOURS = 3
NAME = re.compile(r"[A-Za-z0-9._]+")

SCRIPT = """
const page_ = await openTab('https://www.instagram.com/direct/inbox/');
let tree = '';
for (let i = 0; i < 8; i++) { await sleep(2000); tree = (await snapshot(page_)).tree || tree; if (/대화 리스트/.test(tree) && SENDERS.some(s => tree.includes(s))) break; }
const lines = tree.split('\\n');
console.log('RESULT ' + JSON.stringify({
  login: /\\/accounts\\/login/.test(page_.url()),
  account: lines.some(l => l.includes('heading "' + ACCOUNT + '"')),
  listed: SENDERS.filter(s => tree.includes(s)),
  unread: SENDERS.filter(s => lines.some(l => l.includes(s + ' ') && l.includes('읽지 않음')))
}));
"""


def read_config():
    text = CONFIG.read_text()

    def value(key):
        found = re.search(rf"^{key}:[ \t]*(.*)$", text, re.M)
        return found[1].strip().strip("'\"") if found else ""

    block = re.search(r"^dm_senders:[ \t]*\n((?:[ \t]+-.*\n?)+)", text, re.M)
    senders = [line.split("-", 1)[1].strip().strip("'\"") for line in block[1].splitlines()] if block else []
    options = re.search(r"^browser_options:[ \t]*(.*)$", text, re.M)
    raw = options[1].strip() if options else ""
    if len(raw) > 1 and raw[0] == raw[-1] and raw[0] in "'\"":
        raw = raw[1:-1]
    return value("instagram_account"), senders, shlex.split(raw)


def warn(text):
    """같은 문제는 하루에 한 번만 알린다."""
    print(text)
    if WARNED.exists() and time.time() - WARNED.stat().st_mtime < 86400 and WARNED.read_text() == text:
        return
    WARNED.write_text(text)
    subprocess.run(["osascript", "-e", "on run argv", "-e", 'display notification (item 1 of argv) with title "릴스 판정"',
                    "-e", "end run", text], capture_output=True)


def main():
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < LOCK_HOURS * 3600:
        print("이전 조사가 아직 진행 중입니다.")
        return 1
    if QUEUE.exists() and re.search(r"^- \[ \] ", QUEUE.read_text(), re.M):
        print("대기 중인 릴스가 있습니다.")
        return 0
    account, senders, options = read_config()
    if not senders or not all(NAME.fullmatch(n) for n in [account, *senders]):
        warn("설정 파일의 계정 이름을 확인해 주세요.")
        return 2
    aside = shutil.which("aside") or os.path.expanduser("~/.local/bin/aside")
    code = f"const ACCOUNT = {json.dumps(account)}, SENDERS = {json.dumps(senders)};" + SCRIPT
    try:
        done = subprocess.run([aside, "repl", "--agent", "claude-code", "--title", "새 DM 확인", *options, code],
                              capture_output=True, text=True, timeout=75)
    except (OSError, subprocess.TimeoutExpired):
        warn("Aside에 연결하지 못해 DM을 확인하지 못했습니다.")
        return 2
    found = re.search(r"^RESULT (.*)$", done.stdout, re.M)
    if not found:
        warn("Aside에 연결하지 못해 DM을 확인하지 못했습니다.")
        return 2
    result = json.loads(found[1])
    if result["login"] or not result["account"]:
        warn(f"인스타그램이 @{account}로 로그인돼 있지 않습니다. Aside에서 로그인해 주세요.")
        return 2
    WARNED.unlink(missing_ok=True)
    print("새 메시지: " + (", ".join(result["unread"]) or "없음"))
    return 0 if result["unread"] else 1


if __name__ == "__main__":
    sys.exit(main())
