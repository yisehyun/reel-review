#!/usr/bin/env python3
"""인스타그램 계정을 팔로우만 한다. 언팔로우는 하지 않는다. Aside 브라우저 전용이다.

작업 폴더에서 실행한다.
    python3 ig_follow.py 계정명

- 프로필 버튼이 정확히 "팔로우" 또는 "맞팔로우하기"일 때만 한 번 누른다.
- "팔로잉", "요청됨" 등 다른 상태면 누르지 않는다. 누르면 언팔로우 메뉴가 열리기 때문이다.
- 누른 뒤 프로필을 다시 열어 상태를 확인한다. 같은 실행에서 다시 누르지 않는다.
결과: followed(팔로우됨), already(이미 팔로우), requested(비공개 계정에 요청됨), blocked(눌렀지만 안 됨), unknown.
종료 코드 0은 followed, already, requested. 1은 blocked. 2는 실행 실패나 unknown.
"""
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys

ROOT = pathlib.Path.cwd()
CONFIG = ROOT / "reel-review.config.yaml"
NAME = re.compile(r"[A-Za-z0-9._]{1,30}")

SCRIPT = r"""
const FOLLOW = ['팔로우', '맞팔로우하기', 'Follow', 'Follow Back'];
const DONE = ['팔로잉', 'Following'];
const REQ = ['요청됨', 'Requested'];
const state = (p) => p.evaluate((all) => { const t = [...document.querySelectorAll('header button')].map(b => b.innerText.trim()); return t.find(x => all.includes(x)) || null; }, [...FOLLOW, ...DONE, ...REQ]);
const p = await openTab('https://www.instagram.com/' + USER + '/');
let result = 'unknown', before = null, after = null, notice = '';
if (/\/accounts\/login/.test(p.url())) result = 'login';
else {
  before = await state(p);
  if (DONE.includes(before)) result = 'already';
  else if (REQ.includes(before)) result = 'requested';
  else if (FOLLOW.includes(before)) {
    await p.locator('header').getByRole('button', { name: before, exact: true }).first().click();
    for (let i = 0; i < 6; i++) { await sleep(500); const t = await p.evaluate(() => document.body.innerText.split('\n').filter(l => /팔로우할 수|제한|나중에 다시|try again later|restrict/i.test(l)).join(' / ')); if (t) { notice = t; break; } }
    await sleep(2500);
    await p.goto('https://www.instagram.com/' + USER + '/');
    after = await state(p);
    result = DONE.includes(after) ? 'followed' : REQ.includes(after) ? 'requested' : 'blocked';
  }
}
await closeTab(p);
console.log('RESULT ' + JSON.stringify({ user: USER, result, before, after, notice: notice.slice(0, 200) }));
"""


def read_config():
    text = CONFIG.read_text()
    options = re.search(r"^browser_options:[ \t]*(.*)$", text, re.M)
    raw = options[1].strip() if options else ""
    if len(raw) > 1 and raw[0] == raw[-1] and raw[0] in "'\"":
        raw = raw[1:-1]
    return shlex.split(raw)


def main():
    if len(sys.argv) != 2 or not NAME.fullmatch(sys.argv[1]):
        print(__doc__)
        return 2
    aside = shutil.which("aside") or os.path.expanduser("~/.local/bin/aside")
    code = f"const USER = {json.dumps(sys.argv[1])};" + SCRIPT
    try:
        done = subprocess.run([aside, "repl", "--agent", "claude-code", "--title", "팔로우", *read_config(), code],
                              capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"Aside 실행 실패: {e}")
        return 2
    found = re.search(r"^RESULT (.*)$", done.stdout, re.M)
    if not found:
        print("결과를 읽지 못했습니다.\n" + done.stdout[-600:] + done.stderr[-300:])
        return 2
    result = json.loads(found[1])
    print(json.dumps(result, ensure_ascii=False))
    return {"followed": 0, "already": 0, "requested": 0, "blocked": 1}.get(result["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
