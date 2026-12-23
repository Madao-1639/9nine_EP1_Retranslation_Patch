"""`tool/mdf.plain_variants()` 的回归测试：单元用例、简中语料与官方数据 oracle。

用途：`plain` / `plain2` 两个槽的语义（读音版 / 基字版）是从官方 scn 反推出来的，
规则改动必须重跑本脚本，命中数不是 4839/4839 就说明改坏了。

用法（从项目根执行）：

    mamba run -n GalRev python script/verify_plain.py

判据：
  1. 单元用例全过（含 ruby、控制码、`\\n`、颜色标记）；
  2. 简中对白和选项不得有残缺的控制码或换行符，已有 plain 必须与正文一致；
     各脚本与总计的条数、字符数必须与 `resource/chs_text/_index.json` 一致。
  3. 提供官方脚本时，17 个 scn 的 **全部 4839 个 arity-4 语言块**逐值吻合。

退出码 0 = 全过。
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tool import mdf, textset

NL = mdf.NEWLINE

# (正文, 期望 plain(读音版), 期望 plain2(基字版))
CASES = [
    ("abc", "abc", "abc"),
    ("a" + NL + "b", "ab", "ab"),
    ("因为100％的私心。", "因为100％的私心。", "因为100％的私心。"),
    # ruby：`[よみ,N]` + 后随 N+1 个基字
    ("俺の『[しろみつがわ,3]白巳津川』が" + NL + "スポンサー",
     "俺の『しろみつがわ』がスポンサー", "俺の『白巳津川』がスポンサー"),
    # 控制码与 ruby 混排
    ("学校%p-1;%fＭＳ ゴシック;――%p;%fuser;[はくせん,1]白泉学園" + NL + "の教師",
     "学校――はくせん学園の教師", "学校――白泉学園の教師"),
    # 颜色标记
    ("「#FF0000;赤#;」", "「赤」", "「赤」"),
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    bad = 0
    for text, want_read, want_base in CASES:
        got = mdf.plain_variants(text)
        if got == (want_read, want_base):
            print(f"OK   {got!r}")
        else:
            bad += 1
            print(f"FAIL {got!r}")
            print(f"     期望 {(want_read, want_base)!r}")
    print(f"\n单元用例：{len(CASES) - bad}/{len(CASES)} 通过")

    for kind, expected in ((textset.MESSAGES, 9327), (textset.SELECTS, 9)):
        count = 0
        for row in textset.iter_records("resource/chs_text", kind):
            count += 1
            text = row["text"]
            plain = mdf.plain_variants(text)
            key = row.get("row", row.get("index"))
            if any(c in plain[1] for c in "\\%\r\n"):
                print(f"行内标记异常 {row['script']} scene{row['scene']} {kind}[{key}]")
                bad += 1
            if row.get("plain") and tuple(row["plain"]) != plain:
                print(f"plain 不符 {row['script']} scene{row['scene']} {kind}[{key}]")
                bad += 1
        print(f"简中 {kind}：{count}/{expected}")
        if count != expected:
            bad += 1

    # 语料统计必须与 _index.json 一致（字符数/条数随改文本同步更新）
    index_path = "resource/chs_text/_index.json"
    script_dir = "resource/chs_text/scripts"
    if os.path.exists(index_path):
        with open(index_path, encoding="utf-8") as fp:
            index = json.load(fp)
        index_bad = bad
        names = sorted({f[:-6] for f in os.listdir(script_dir)
                        if f.endswith(".jsonl") and not f.endswith(".selects.jsonl")})
        if names != sorted(index.get("scripts", {})):
            print(f"_index 脚本清单不符：语料 {names} / index {sorted(index.get('scripts', {}))}")
            bad += 1
        totals = {"scripts": 0, "messages": 0, "selects": 0, "chars": 0}
        for name in names:
            rows = textset.records_for("resource/chs_text", name, textset.MESSAGES)
            sels = textset.records_for("resource/chs_text", name, textset.SELECTS)
            got = {
                "messages": len(rows),
                "selects": len(sels),
                "chars": sum(len(r["text"] or "") for r in rows),
            }
            want = index.get("scripts", {}).get(name, {})
            for k, v in got.items():
                if want.get(k) != v:
                    print(f"_index 统计不符 {name}.{k}：index={want.get(k)} 语料={v}")
                    bad += 1
            totals["scripts"] += 1
            for k in ("messages", "selects", "chars"):
                totals[k] += got[k]
        for k, v in totals.items():
            if index.get("totals", {}).get(k) != v:
                print(f"_index totals.{k}：index={index.get('totals', {}).get(k)} 语料={v}")
                bad += 1
        print(f"_index 统计：{'一致' if bad == index_bad else '存在不符'}")

    scn_dir = "resource/official_scn/scn"
    if not os.path.isdir(scn_dir):
        print(f"跳过 oracle：找不到 {scn_dir}")
        return 0 if bad == 0 else 1

    ok = miss = 0
    for fn in sorted(os.listdir(scn_dir)):
        if not fn.endswith(".scn"):
            continue
        script = mdf.MdfScript(open(os.path.join(scn_dir, fn), "rb").read(), fn)
        for msg in script.iter_messages():
            for blk in msg.blocks:
                if len(blk.plains) != 2 or blk.text is None:
                    continue
                got = mdf.plain_variants(blk.text)
                want = (blk.plains[0][0], blk.plains[1][0])
                if got == want:
                    ok += 1
                else:
                    miss += 1
                    if miss <= 3:
                        print(f"\nMISMATCH {fn} scene{msg.scene} row{msg.row} {blk.lang}")
                        print(f"  got  {got!r}")
                        print(f"  want {want!r}")
    print(f"官方 oracle：命中 {ok} / 不符 {miss}（判据 4839/0）")
    return 0 if bad == 0 and miss == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
