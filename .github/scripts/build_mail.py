# 通知メールの件名と本文を作る
# - data/status.json のいちばん新しい調査（runs[0]）を見る
# - その調査で見つかった公演（runs[0].new に入っている id）を data/shows.json から引く
# - 新着が無くても「今回はなし」を作る（＝仕組みが動いている印）
# - push で動いたとき、ひとつ前のコミットと runs[0] が同じなら送らない（同じ調査のメールを2回送らない）
# 使い方：python build_mail.py [test]
import json
import os
import subprocess
import sys

PAGE = "https://ryota-uno.github.io/live-watch/"
test = len(sys.argv) > 1 and sys.argv[1] == "test"


def out(key, value):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        f.write(f"{key}={value}\n")


with open("data/status.json", encoding="utf-8") as f:
    status = json.load(f)
with open("data/shows.json", encoding="utf-8") as f:
    shows = json.load(f).get("shows", [])

runs = status.get("runs", [])
run = runs[0] if runs else None

# 同じ調査のメールを2回送らない：ひとつ前のコミットの runs[0] と比べる
if not test:
    try:
        prev = json.loads(subprocess.run(["git", "show", "HEAD~1:data/status.json"],
                                         capture_output=True, text=True, encoding="utf-8", check=True).stdout)
        prev_run = (prev.get("runs") or [None])[0]
    except Exception:
        prev_run = None  # ひとつ前が読めないときは、送る側に倒す
    if prev_run is not None and prev_run == run:
        out("skip", "true")
        print("新しい調査の記録が無いので送らない")
        sys.exit(0)

lines = []
if test:
    subject = "【テスト】来日ライブ見張り番"
    lines += ["これはテストメールです。", "このメールが届いていれば、通知の仕組みは動いています。", ""]
    if run:
        lines.append(f"いちばん新しい調査：{run.get('at')}（{run.get('scope')}）")
    else:
        lines.append("まだ調査は1回も動いていません。")
elif not run:
    subject = "来日ライブ見張り番：調査の記録が空です"
    lines.append("status.json に調査の記録がありません。仕組みを確かめてください。")
else:
    ids = set(run.get("new", []))
    found = [s for s in shows if s.get("id") in ids]
    if found:
        subject = f"🎤 来日情報 {len(found)}件"
        for s in found:
            lines += [
                f"■ {s.get('artist')}（{s.get('kind')}）" + ("　⚠️ 未確認（検索結果の文だけ。出どころのページは開けていない）" if s.get("verified") is False else ""),
                f"  {s.get('title')}",
                f"  日程：{s.get('dates') or '未発表'}",
                f"  会場：{s.get('place') or '未発表'}",
                f"  チケット：{s.get('sale') or '未発表'}",
                f"  出どころ：{s.get('source_name') or ''} {s.get('source_url') or ''}".rstrip(),
                "",
            ]
        lines.append("日付・会場は必ず出どころのページで確かめてください。")
    else:
        subject = "来日情報 今回はなし"
        lines.append("今回の調査では、新しい来日・ライブ情報は見つかりませんでした。")
    lines.append("")
    lines.append(f"調査：{run.get('at')}（対象：{run.get('scope')}）")
    ng = [x.get("name") for x in run.get("sources", []) if x.get("result") == "ng"]
    if ng:
        lines.append("調べられなかった場所：" + "、".join(ng))

lines += ["", f"一覧ページ：{PAGE}"]

with open("mail.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
out("skip", "false")
out("subject", subject)
print(subject)
