#!/usr/bin/env python3
"""인스타그램 게시물을 저장하고 '저장됨'의 컬렉션에 넣는다. Aside 브라우저 전용이다.

작업 폴더에서 실행한다.
    python3 ig_collection.py 컬렉션이름 게시물ID [게시물ID ...]

게시물ID는 instagram.com/p/ID/ 또는 /reel/ID/ 의 ID다. 컬렉션이 없으면 만든다.
웹의 선택 화면에는 게시물 주소가 없어서, 방금 저장한 게시물이 맨 앞에 온다는 점을 써서 고른다.
이미 저장돼 있지만 이 컬렉션에 없는 게시물은 저장을 풀었다가 다시 저장해 맨 앞으로 올린다.
끝나면 컬렉션 안의 게시물 주소를 읽어 대조한다.
종료 코드 0은 모두 들어감, 1은 일부 빠짐, 2는 실행 실패.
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
ID = re.compile(r"[A-Za-z0-9_-]{5,20}")

SCRIPT = r"""
const sleepy = (ms) => sleep(ms);
const base = 'https://www.instagram.com/' + ACCOUNT + '/saved/';
const tiles = (p) => p.evaluate(() => [...document.querySelector('[role=dialog]').querySelectorAll('*')].filter(e => getComputedStyle(e).backgroundImage.startsWith('url')).length);
async function colHref(p) {
  await p.goto(base); await sleepy(5000);
  return p.evaluate((n) => { const a = [...document.querySelectorAll('a[href*="/saved/"]')].find(a => a.innerText.trim().split('\n').includes(n)); return a ? a.getAttribute('href') : null; }, NAME);
}
async function colIds(p, href) {
  await p.goto('https://www.instagram.com' + href); await sleepy(6000);
  return p.evaluate(() => [...new Set([...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => /\/(p|reel)\//.test(h)).map(h => h.split('/').filter(Boolean).pop()))]);
}
const p = await openTab(base);
await sleepy(4000);
if (/\/accounts\/login/.test(p.url())) { console.log('RESULT ' + JSON.stringify({ error: 'login' })); }
else {
  let href = await colHref(p);
  const before = href ? await colIds(p, href) : [];
  const todo = IDS.filter(id => !before.includes(id));
  const steps = [];
  for (const id of todo) {
    await p.goto('https://www.instagram.com/p/' + id + '/'); await sleepy(4500);
    const labels = () => p.evaluate(() => [...document.querySelectorAll('section svg[aria-label]')].map(x => x.getAttribute('aria-label')));
    let l = await labels();
    if (l.includes('삭제')) { await p.locator('section svg[aria-label="삭제"]').first().click(); await sleepy(2500); l = await labels(); }
    if (l.includes('저장')) { await p.locator('section svg[aria-label="저장"]').first().click(); await sleepy(2500); }
    steps.push(id + ':' + ((await labels()).includes('삭제') ? 'saved' : 'not_saved'));
    await sleepy(1500);
  }
  if (todo.length) {
    if (href) {
      await p.goto('https://www.instagram.com' + href); await sleepy(5000);
      await p.locator('main svg[aria-label="옵션 수정"]').first().click(); await sleepy(1500);
      await p.locator('[role=dialog]').getByText('저장된 항목에서 추가', { exact: true }).click(); await sleepy(4000);
    } else {
      await p.goto(base); await sleepy(5000);
      await p.getByRole('button', { name: '+ 새 컬렉션' }).click(); await sleepy(2000);
      await p.locator('[role=dialog] input').first().fill(NAME);
      await p.locator('[role=dialog]').getByText('다음', { exact: true }).click(); await sleepy(4000);
    }
    const n = Math.min(todo.length, await tiles(p));
    for (let i = 0; i < n; i++) {
      const r = await p.evaluate((i) => { const e = [...document.querySelector('[role=dialog]').querySelectorAll('*')].filter(e => getComputedStyle(e).backgroundImage.startsWith('url'))[i]; e.scrollIntoView({ block: 'center' }); const b = e.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }, i);
      await p.mouse.click(r[0], r[1]);
      await sleepy(400);
    }
    await p.locator('[role=dialog]').getByText('완료', { exact: true }).click(); await sleepy(5000);
    href = href || await colHref(p);
  }
  const after = href ? await colIds(p, href) : [];
  console.log('RESULT ' + JSON.stringify({ collection: href, steps, missing: IDS.filter(id => !after.includes(id)), extra: after.filter(id => !IDS.includes(id) && !before.includes(id)) }));
}
"""


def read_config():
    text = CONFIG.read_text()
    account = re.search(r"^instagram_account:[ \t]*(.*)$", text, re.M)
    options = re.search(r"^browser_options:[ \t]*(.*)$", text, re.M)
    raw = options[1].strip() if options else ""
    if len(raw) > 1 and raw[0] == raw[-1] and raw[0] in "'\"":
        raw = raw[1:-1]
    return (account[1].strip().strip("'\"") if account else ""), shlex.split(raw)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    name, ids = sys.argv[1], sys.argv[2:]
    if not name.strip() or len(name) > 30 or not all(ID.fullmatch(i) for i in ids):
        print("컬렉션 이름이나 게시물 ID를 확인해 주세요.")
        return 2
    account, options = read_config()
    if not re.fullmatch(r"[A-Za-z0-9._]+", account):
        print("설정 파일의 instagram_account를 확인해 주세요.")
        return 2
    aside = shutil.which("aside") or os.path.expanduser("~/.local/bin/aside")
    code = f"const ACCOUNT = {json.dumps(account)}, NAME = {json.dumps(name)}, IDS = {json.dumps(ids)};" + SCRIPT
    try:
        done = subprocess.run([aside, "repl", "--agent", "claude-code", "--title", "컬렉션에 넣기", *options, code],
                              capture_output=True, text=True, timeout=60 + 25 * len(ids))
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"Aside 실행 실패: {e}")
        return 2
    found = re.search(r"^RESULT (.*)$", done.stdout, re.M)
    if not found:
        print("결과를 읽지 못했습니다.\n" + done.stdout[-800:] + done.stderr[-400:])
        return 2
    result = json.loads(found[1])
    print(json.dumps(result, ensure_ascii=False))
    if result.get("error"):
        return 2
    return 1 if result["missing"] or result["extra"] else 0


if __name__ == "__main__":
    sys.exit(main())
