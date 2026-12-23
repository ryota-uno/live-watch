# 見張り役：最後の調査から stale_days（ふつう4日）を超えていたら「止まっているかも」メールを作る
# - 調査の記録が1件も無いときも知らせる
# - 手動で動かしたとき（test）は、止まっていなくても必ずメールを作る（届くかの確認用）
# 使い方：python check_stale.py [test]
import json
import os
import sys
from datetime import datetime, timedelta, timezone

PAGE = "https://ryota-uno.github.io/live-watch/#status"
JST = timezone(timedelta(hours=9))
test = len(sys.argv) > 1 and sys.argv[1] == "test"


def out(key, value):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        f.write(f"{key}={value}\n")


with open("data/status.json", encoding="utf-8") as f:
    status = json.load(f)
runs = status.get("runs", [])
limit = status.get("stale_days", 4)
now = datetime.now(JST)

last = None
if runs:
    try:
        # 先頭の「YYYY-MM-DD HH:MM」だけ読む（後ろに曜日などが付いていても読めるように）
        last = datetime.strptime(str(runs[0].get("at", ""))[:16], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    except ValueError:
        last = None
if runs and last:
    days = (now - last).days
    stale = days > limit
    what = f"最後の調査：{runs[0]['at']}（{days}日前・対象：{runs[0].get('scope')}）"
elif runs:
    stale = True  # 時刻が読めないときは、知らせる側に倒す
    what = f"最後の調査の時刻が読めません：{runs[0].get('at')!r}（status.json の at の形を確かめてください）"
else:
    stale = True
    what = "調査の記録が1件もありません。"

if not stale and not test:
    out("send", "false")
    print("動いている：" + what)
    sys.exit(0)

subject = "【テスト】見張り役のメール" if test and not stale else "⚠️ 来日ライブ見張り番が止まっているかも"
lines = [
    "これは見張り役のテストメールです。止まっていなくても送っています。" if test and not stale
    else f"最後の調査から{limit}日を超えています。定期調査が止まっているかもしれません。",
    "",
    what,
    "",
    "確かめること：",
    "・claude.ai の「スケジュール済みタスク」で、来日ライブ見張り番の実行履歴にエラーが出ていないか",
    "・りぼんに「来日ライブ見張り番が止まってるかも」と伝える",
    "",
    f"動作状況：{PAGE}",
]
with open("mail.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
out("send", "true")
out("subject", subject)
print(subject)
