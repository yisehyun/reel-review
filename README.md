# reel-review

"댓글 달면 알려드려요" 릴스를 Claude가 대신 확인하고, 직접 해본 뒤 별점과 근거를 리포트로 남기는 Claude Code 스킬입니다.

## 설치

```
/plugin marketplace add yisehyun/reel-review
/plugin install reel-review@reel-review
```

받은 폴더에서 설치하려면 `yisehyun/reel-review` 대신 폴더 경로를 넣습니다.

플러그인 없이 쓰려면 `skills/reel-review` 폴더를 `~/.claude/skills/`에 복사합니다.

## 준비물

- Claude Code
- 인스타그램에 로그인된 브라우저와 연결 도구 (Claude in Chrome, Aside 등)
- 릴스를 받을 전용 인스타그램 계정. DM을 안 쓰고 링크만 넣을 거라면 없어도 됩니다.

## 선택: 영상 화면 읽기

아래 도구를 준비하면 릴스 링크만으로 영상 장면을 읽습니다. 없어도 스킬은 돌아가고, 이때는 브라우저로 화면을 찍거나 캡션을 읽습니다. 말소리를 글로 바꾸는 기능은 넣지 않았습니다.

1. [ffmpeg](https://ffmpeg.org/download.html)를 설치합니다.
2. [yt-dlp 릴리스](https://github.com/yt-dlp/yt-dlp/releases)에서 컴퓨터에 맞는 파일을 받아 이름을 `yt-dlp`로 바꿉니다. 이 저장소에는 AI 에이전트의 상호작용을 막는 안내문이 있으니 직접 받는 편이 낫습니다.
3. [claude-video 릴리스](https://github.com/bradautomates/claude-video/releases)에서 `watch.skill`을 받아 압축을 풉니다.
4. `reel-review.config.yaml`의 `video_tool`에 `watch.py` 경로를, `video_bin`에 `yt-dlp`가 있는 폴더를 적습니다.

macOS에서 yt-dlp 2026.12.12와 watch 0.3.2로 시험했습니다. 104초 릴스를 받아 장면으로 나누는 데 약 11초 걸렸습니다.

## 사용법

빈 폴더에서 Claude Code를 열고 말하면 됩니다. 처음 한 번은 계정과 브라우저를 물어보고 설정 파일을 만듭니다.

- "이 릴스 진짜 되는지 해봐 (링크)"
- "DM 온 릴스 봐줘"
- "이어서 판정해줘"

## 정해진 시간에 돌리기

쓰는 예약 도구에 "예약 실행이다. reel-review 스킬로 새 릴스를 조사해줘"를 등록합니다. 한 번에 3개까지 조사하고, 가입이나 댓글처럼 승인이 필요한 일은 `queue.md`에 적어둡니다. 조사 중인 릴스의 영상은 묻지 않고 받습니다.

Aside를 쓰면 `scripts/check_dm.py`를 먼저 돌려 새 메시지가 있을 때만 Claude를 켤 수 있습니다. 종료 코드 0이면 할 일이 있고, 1이면 없고, 2면 확인에 실패한 것입니다. macOS에서 Orca 자동화로 시험했습니다.

## 결과

- `reports/`: 별점, 한 줄 평, 주장별 확인 결과
- `runs/`: 릴스별 실행 기록
- `saved/`: 주제별 폴더. 릴스마다 한 파일이 있고 `saved/README.md`에 주제별 목록이 있습니다. `instagram_collections: true`면 인스타그램 '저장됨'의 같은 이름 컬렉션에도 넣습니다.
- `later.md`: 나중에 해볼 것
- `queue.md`: 예약 실행이 찾은 릴스와 승인 기다리는 일

## 확인받는 일

댓글, DM, 가입, 파일 다운로드는 매번 확인받고 합니다. 결제는 하지 않습니다. 비밀번호는 설정 파일에 적지 않고, 로그인은 브라우저에서 직접 합니다.

전용 계정이라면 설정에 `auto_engage: true`를 넣어 자료를 받는 데 필요한 일을 묻지 않고 하게 할 수 있습니다. 작성자가 정한 댓글 달기, 작성자 팔로우, 작성자 답장 DM의 자료 버튼 누르기가 여기에 들어갑니다. DM에 글 쓰기, 가입, 다운로드는 그대로 확인받습니다. 팔로우는 `scripts/ig_follow.py`로만 하고 언팔로우는 하지 않습니다. 새 계정으로 댓글과 팔로우를 몰아서 하면 인스타그램이 팔로우를 잠시 막을 수 있습니다.
