#!/usr/bin/env python3
"""같은 유튜브 영상으로 글이 두 번 올라가는 것을 막는다.

유튜브 요약 글은 본문에 {% include video id="<영상ID>" provider="youtube" %} 를
넣는다. 이 ID 를 기준으로 _posts/ 에 이미 같은 영상 글이 있는지 확인한다.
(2026-12 에 같은 영상으로 글이 두 번 발행된 일이 두 번 있었다.)

사용법
  # 글을 만들기 전에: 이미 있으면 기존 글을 출력하고 exit 1
  python3 .github/scripts/video_exists.py "https://www.youtube.com/watch?v=OuiJiD18ndU"
  python3 .github/scripts/video_exists.py https://youtu.be/OuiJiD18ndU
  python3 .github/scripts/video_exists.py OuiJiD18ndU

  # 저장소 전체 점검: 같은 영상을 쓰는 글이 2개 이상이면 exit 1
  python3 .github/scripts/video_exists.py --all

exit code: 0 = 없음(발행 가능) / 1 = 이미 있음(건너뛰기) / 2 = 입력 오류
"""
import pathlib
import re
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
POSTS = ROOT / "_posts"

ID_RE = r"[A-Za-z0-9_-]{11}"
# 글 본문에서 영상 ID 를 찾는 패턴: include 태그가 기준, 출처 링크도 함께 본다
POST_PATTERNS = [
    re.compile(r'include\s+video\s+id="(' + ID_RE + r')"'),
    re.compile(r"youtube(?:-nocookie)?\.com/(?:watch\?(?:[^\s)\"']*&)?v=|embed/|shorts/|live/)(" + ID_RE + r")"),
    re.compile(r"youtu\.be/(" + ID_RE + r")"),
]


def parse_id(arg: str):
    """URL 또는 ID 에서 11자리 영상 ID 를 뽑는다."""
    arg = arg.strip()
    if re.fullmatch(ID_RE, arg):
        return arg
    for p in POST_PATTERNS[1:]:
        m = p.search(arg)
        if m:
            return m.group(1)
    return None


def front_matter_value(text: str, key: str):
    m = re.search(r"^" + key + r":\s*\"?([^\"\n]+)\"?\s*$", text, re.M)
    return m.group(1).strip() if m else None


def index_posts():
    """영상 ID -> [(파일, 제목, permalink)]"""
    found = defaultdict(list)
    for f in sorted(POSTS.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        ids = set()
        for p in POST_PATTERNS:
            ids.update(p.findall(text))
        for vid in ids:
            found[vid].append((
                f.relative_to(ROOT).as_posix(),
                front_matter_value(text, "title") or "",
                front_matter_value(text, "permalink") or "",
            ))
    return found


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    index = index_posts()

    if argv[1] == "--all":
        dups = {k: v for k, v in index.items() if len(v) > 1}
        if not dups:
            print("중복 없음: 모든 유튜브 영상이 글 하나에만 쓰였습니다.")
            return 0
        for vid, posts in sorted(dups.items()):
            print(f"중복 영상 {vid}:")
            for path, title, link in posts:
                print(f"  - {path}  ({title})")
        return 1

    vid = parse_id(argv[1])
    if not vid:
        print(f"유튜브 영상 ID 를 찾지 못했습니다: {argv[1]}", file=sys.stderr)
        return 2
    posts = index.get(vid)
    if not posts:
        print(f"없음: 영상 {vid} 로 쓴 글이 없습니다. 발행해도 됩니다.")
        return 0
    print(f"이미 있음: 영상 {vid} 로 쓴 글이 있습니다. 건너뛰세요.")
    for path, title, link in posts:
        print(f"  - {path}  ({title})  https://joonhyoung.github.io{link}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
