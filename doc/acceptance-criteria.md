# 验收标准与复跑方式

所有命令都从项目根执行，环境 `GalRev`（`mamba run -n GalRev python …`）。`<游戏目录>` = Steam 库下的 `steamapps/common/nine_kokoiro`（本机具体路径见 `AGENTS.md`「环境」；文档只写占位符）。

## 0. 前置：官方文件在本地解包

```powershell
mamba run -n GalRev python script/unpack_xp3.py "<游戏目录>/data.xp3" `
    --cx-profile resource/cx/profile_9nine.json --only scn/ --out resource/official_scn
```
（产物 `resource/official_scn/` 是游戏本体内容，已 gitignore，可随时重建。）

## 1. Cx 实现与 GARbro 逐字节一致

```powershell
mamba run -n GalRev python script/verify_cx.py
```
**判据**：5/5 黄金向量通过（scn a01/a09、startup.tjs、syslangtext_cn.ini、embfontlist.tjs）。黄金向量取自 GARbro 的 `ICrypt.Decrypt` 输出，21/21 条目逐字节一致（17 scn + startup.tjs + syslangtext_cn.ini + help_conf_cn.txt + embfontlist.tjs），回归不依赖 .NET 宿主。依据：`script/verify_cx.py`。

## 2. 文本提取（两侧）

> 语料是**唯一来源**：`resource/chs_text` 与 `resource/official_{jp,en,cn}` 已入库、并经人工修订（繁体字形、显示名、选项译文，见 `doc/text-model.md` §4/§6）。本节的 `script/extract_text.py` **仅留档、不参与交付**——重跑会把语料覆盖回民汉原件/官方原件，要改文本请直接改语料。

```powershell
mamba run -n GalRev python script/extract_text.py --from-xp3 <明文包>/unencrypted.xp3 --lang cn --out resource/chs_text
foreach ($l in "cn","jp","en") { mamba run -n GalRev python script/extract_text.py --from-dir resource/official_scn --lang $l --out "resource/official_$l" }
```
**判据**：每侧 17 个脚本、9327 行、9 条选择支；`_index.json` 记录来源/脚本名/行数/字符数；重复运行 `_index.json` 哈希相同（幂等）。

> ⚠️ `resource/chs_text` **不是**民汉原件：繁体字形、显示名、选项译文经人工修订（见 `doc/text-model.md` §4/§6）；误跑 `extract_text.py --lang cn` 会把它覆盖回民汉原件，回头要 `git checkout -- resource/chs_text` 取回修订版；正常流程不需要跑它。

## 3. 行数严格一致 + 末尾行语义抽查

```powershell
mamba run -n GalRev python script/verify_extract.py --base resource/official_jp --target resource/chs_text --out resource/verify
```
**判据**：17/17 脚本行数、场景标签、行键、选择支全部一致，问题项 **0**；`resource/verify/endlines.json` 是每脚本末尾 3 行的对照，17 个脚本的末行语义一一对应（如 `a16` 末行 `%p-1;%fＭＳ ゴシック;` 控制码两侧同形）。依据：`script/verify_extract.py`、`resource/verify/endlines.json`。

简中正文有 2,348 个换行，比日文少 495 个，ruby 少 3 处。统计见 `resource/verify/report.json` 的 `markup_target` 和 `markup_base`。

运行 `python script/verify_plain.py` 检查 9,327 条简中对白和 9 个选项。去掉有效标记后不能残留反斜杠、半角百分号或实际换行，已有的两份纯文本须分别与正文推导值一致。即使本地没有官方脚本，语料检查也会执行。

回归时复查 `a05:22` 的字体复位、`a06:416`、`a07:347` 和 `a16:16` 的换行，以及 `a11:181` 中的 `100％的私心。`。位置为 `resource/chs_text/scripts/<脚本名>.txt.jsonl` 的行号。游戏内分别检查新出现的正文与回看，确保换行后没有多余字母，百分号后的文字和引号完整。

## 4. 四轨产物（`script/extend_lang.py`）

```powershell
mamba run -n GalRev python script/extend_lang.py --official resource/official_scn/scn --text resource/chs_text --out tmp/build/lang4
```
**判据**：9327 行各追加第 4 块（`sc`）、9 条选择支各追加第 4 项；每行前 3 块逐值等于官方、第 4 块的 `name`/`text`/`plain` 等于语料、选择支前 3 项不变。第 4 块的 arity **照抄 cn 块**（不按译文是否含标记判断），两个 plain 变体同值时**共用一槽**。`plain` 用 `tool.mdf.plain_variants()` 校验（读音版/基字版，含删 `%…;` 控制码）。依据：`script/extend_lang.py` 内置闸 + `script/verify_plain.py`（官方 oracle 4839/4839）。

## 5. 四轨产物复核（`script/verify_lang4.py`）

```powershell
mamba run -n GalRev python script/verify_lang4.py --official resource/official_scn/scn --built tmp/build/lang4/scn --text resource/chs_text
```
**判据**：`{"rows": 9327, "blocks4": 9327, "selects": 9, "text_ok": 9327, "plain_ok": 2395, "name_ok": 5900}`；另含「产物幂等（再解析再序列化逐字节一致）」与「前 3 块未改动」，问题项 0 才算过。`plain_ok` 校验两个槽（读音版/基字版），不只第一个。依据：`script/verify_lang4.py`。

## 5.5 界面贴图改字

界面贴图里的文字是烘死位图的，改它等于改图。**制作规格（每页字体/字号/光栅化参数/对齐/擦除窗口）在 `doc/ui-textures.md`**，本节只留流程与验收：

1. 解出目标标签层：`tool/pimg.py` 取 chunk → `tool/tlg.py` 解码（自动判 TLG5/TLG6/`TLG0.0\0sds` 外壳，**不再需要 GARbro 转码**；v1.3.2 之后改过的标签层已是我们写的 TLG5，同页背景仍是 TLG6 但不动它）。哪张图的标签层在哪个 chunk 见 `ui-textures.md` §1；
2. 按 `ui-textures.md` §2 的参数重排（字号/字重/超采样/alpha 都是按本页原图标签反解出来的，反解方法见 §3），画布与对齐按 §4；
3. `tool/tlg.encode()` 出 TLG5（`kind` 只能是 TLG5），`tool/pimg.py` 的 `replace_resources()` 写回目标 chunk（布局见 `file-formats.md` §5.3；v2 的阵列字段宽度由工具按需自动加宽，头部两个偏移跟着推）。

**判据**：同 `ui-textures.md` §7 的五条（只动目标 chunk / 回读逐像素一致 / 幂等 / 窗口外零改动 / 设置名与 `help_conf_sc.txt` 顺序对得上）；另，容器零改动往返逐字节一致（v2 布局依据 `file-formats.md` §5.3）。

从仓库根目录独立检查简中贴图的 TLG5 平面长度和标记。

```python
from pathlib import Path
from script.verify_ui_sc import check_tlg5

files = sorted(Path("resource/ui_sc/uipsd/sc").glob("*.pimg"))
assert len(files) == 21
errors = [e for p in files for e in check_tlg5(p.name, p.read_bytes())]
assert not errors, errors
```

在 `8e76f5e` 的原始资源上，`message_sc.pimg` 有 27 条不符合建议写法的压缩记录。重编码后 21 个 PIMG 中 37 张 TLG5 的 2,032 个平面全部通过。以 `v1.3.3` 为底包，替换时先备份旧 `patch3.xp3` 供对照回退。新包只更新 `uipsd/sc/message_sc.pimg`，其余 45 个条目的内容逐字节相同。实机仍需单独验证读档、回看、推进和退出。

## 6. 打包（`script/build_patch.py`）

```powershell
mamba run -n GalRev python script/build_patch.py --scn-dir tmp/build/lang4/scn `
    --official-steam（默认 resource/official_steam/steam.xp3） "<游戏目录>/steam.xp3.orig" --out releases
```
**判据**：产出 `releases/patch3.xp3`（17 个四块 scn）与 `releases/steam.xp3`（官方 4 条保留 + 源码钩子 + 官方原字节码 13,976 B）；钩子里不得含 `System.inform` / `Debug.notice` / `getPlacedPath` 探针（测试构建用 `--allow-probe` 豁免）；脚本自带闸：官方条目字节不变、钩子内容正确、原字节码副本一致、patch3 回读逐条与源 scn 一致（任一不过就不写出）。索引必须每文件一条 `hnfn`（`doc/engine-mechanics.md` §3.1）。依据：`script/build_patch.py`。

## 7. 交付物

| 产物 | 说明 |
|---|---|
| `releases/steam.xp3` | **hook 注入**（约 20 KB）：官方 4 条 + `steam_r18hack.tjs` 源码钩子（注册 `patch3.xp3>scn/`、松散 `scn/`/`font/`、四轨语言表、运行期注册字体）+ `steam_r18hack_orig.tjs`（官方字节码） |
| `releases/patch3.xp3` | **简中剧本 + UI 语料**（约 12 MB）：`scn/a01..a17.txt.scn` 17 个四块脚本；索引每文件一条 `hnfn`（`doc/engine-mechanics.md` §3.1） |
| `releases/font/` | **思源黑体 CN**（Bold/Medium，OFL，约 17 MB）：运行期由钩子注册成 `9nineSC-B/M`（`doc/engine-mechanics.md` §6） |

安装：把官方 `steam.xp3` 改名 `steam.xp3.orig`（备份），复制 `steam.xp3` + `patch3.xp3` 到游戏目录，`font/` 整个目录复制成 `<游戏目录>/font/`。日常更新只换 `patch3.xp3`。`patch.xp3` / `patch2.xp3` 留给第三方补丁（钩子按顺序注册，互不冲突）。

## 8. 内存判据（x32dbg 附加运行中的游戏，用其字符串搜索功能，UTF-16 编码）

不下断点（本作断点即崩），只读内存即可判定四件事：

| 判据 | 数据 |
|---|---|
| 归档是否注册 | `data.xp3>` 1076 处、`adult.xp3>` 925（= adult 条目数）、`patch.xp3>` 22（= 我们包的条目数）、`steam.xp3>` 4（= steam 条目数）、`system.xp3>` 22 |
| 是否注册目录 | `system/` 281 处（`addArchive` 会注册）、`adult/` **0** 处（append 不注册目录） |
| 条目内容是否被采用 | 我们的简中文本（`有一部名为` 等）**0 处**，官方繁中（`以前有一部`）15 处 → `patch.xp3>` 的 scn 从未被打开 |
| 某代码分支是否执行 | `appendlist` **0 处**（`!appendlist.txt` 分支从未执行）、`append_setup.tjs` 1 处（仅 TJS 常量） |

结论：`patch.xp3` / `steam.xp3` / `system.xp3` 都被成功注册，但**同名文件输给 `data.xp3`**；append 清单分支从未执行。

## 9. hook 注入判据

`steam.xp3`（19 KB）内把 `steam_r18hack.tjs` 换成 TJS 源码钩子（官方字节码改名保留并转发），判定依据三条：

1. 弹窗 `STEAM-HOOK` / `STEAM-HOOK-DONE` 出现 → 钩子被执行；
2. 正文第一句 `a01` scene0 row0 = 「有一部名为《轮回转生的莫比乌斯环》的动画。」→ `addAutoPath("steam.xp3>scn/")` 生效，**压过 `data.xp3`**；
3. 副作用与处理：先 `addAutoPath` 后转发时语言回落英文（`multiLangFirstTag="en"`）→ 改为**先转发、后注册**即恢复；首次启动仍需在设置里切一次「繁體中文」。

## 10. 纯追加归档的排除结论

| 名字/形态 | 结论 |
|---|---|
| `patch.xp3`（任意位置/头型/索引名/`hnfn`） | 注册成功，但被 `data.xp3` 压制（简中文本 0 处） |
| `patch2.xp3`/`patch3.xp3` 自动注册 | 源码里 `addAutoPath` 被注释 → 不注册 |
| `system.xp3`/`sysscn.xp3`/`k2compat.xp3`/`debug.xp3` | 前三个注册但优先级不足；`debug.xp3` 在编译期剔除的 debug 分支里 |
| subfolder `<name>.xp3`（`uipsd/cn` 等） | 只注册目录，不注册 xp3 |
| `append/!appendlist.txt` + `patch_append<ID>.xp3` + `append_setup*.tjs` | 均未注册（`appendlist` 0 处，`patch_append1.xp3>` 0 处） |
| 纯白式「在包里放延迟注册的 TJS」 | 唯一可选载体 `scntranstempl.tjs` 在 `@if (DEBUG)` 内，release 剔除 |
| 钩子放 `patch.xp3` 内 + `removeAutoPath` 重注册 | 钩子执行成功，但重排无效（`data.xp3` 仍先命中） |

即：**必须有一个由引擎执行的注入点**；本作可用的只有 `steam.xp3` 里的 `steam_r18hack.tjs`。

## 11. UI 简中闸（`script/verify_ui_sc.py`）

```powershell
mamba run -n GalRev python script/verify_ui_sc.py `
    --patch releases/patch3.xp3 --steam releases/steam.xp3
```

**判据**（任一不过即失败，期望 `问题项：0`）：

1. `patch3.xp3` 里存在 `resource/ui_sc/` 下的全部条目，且回读逐字节等于「语料按打包规则编码」
   （`main/**` 的 `.ini`/`.txt`/`.func` = TVP mode 1，其余原样）；
2. `main/syslangtext_sc.ini` 的 `!section` 结构、键序、行数与官方 `syslangtext_cn.ini` 完全一致，
   且 `textLanguageMenuItem_cn`/`subLanguageMenuItem_cn` 仍是「繁体中文」、`_sc` 是「简体中文」、`EzSaveHelpText` 里保留逗号（`ezsave.tjs` 靠逗号换行）；
3. `main/help_conf_sc.txt` 的键序与官方 `help_conf_cn.txt` 一致；
4. 译文里没有残留繁中/日文专用字（字表 `resource/verify/ui_sc_trad_chars.txt` 为静态数据，随语料维护：官方繁中 UI 文本与既有简中 UI 文本逐字对齐取「被换掉的字」，再减去简中正文语料 `resource/chs_text` 的白名单；命中即说明没转干净——只作线索，最终人工比对）；
5. 钩子只留「转发官方 + 槽位循环（注册 `<slot>.xp3>` 根域、加载 `<slot>_boot.tjs`）」，不含任何目录名/字体/简中逻辑；`patch3.xp3` 根目录的 `patch3_boot.tjs` 负责四条子域 + `font/` + `KAGLoadScript("sc_hook.tjs")`，`sc_hook.tjs`（归档根） 负责语言表、`LoadSysLangText(["sc"])` 与字体钩子；三者都不许带探针。

配套生成/复跑：

```powershell
mamba run -n GalRev python script/extract_ui_sc.py          # 重抽 20 张 pimg + 2 张 attention（已入库，仅按需）
mamba run -n GalRev python script/gen_ui_func.py            # conf_lang.func 覆盖（psd 行改 GetUIFile）
mamba run -n GalRev python script/make_ui_lang_caption.py   # 语言页三行标题贴图 conf_lang_sc.pimg
```

入库/不入库：入库的是**交付语料**（`resource/ui_sc/main/*.{ini,txt}`、`resource/ui_sc/uipsd/sc/*_sc.pimg`、`resource/ui_sc/image/*_sc.png`、`resource/ui_sc/*.tjs`）、渲染规格（`resource/ui_labels/`）与 `resource/verify/` 下的证据；不入库的是游戏本体内容（`resource/official_*/`、`resource/archive/`、`resource/fonts_sc/`，可由 `unpack_xp3.py` / `extract_ui_sc.py` 重建）与字体。
```


```

字体前置：`script/make_ui_lang_caption.py` 读 `resource/ui_labels/conf_lang_labels.json` 的 `font`（默认留空）；不传 `--font` 时回退随包思源黑体并打印警告（字形不是民汉那套，只用于验证管线）。只想验证管线可用 `--font resource/fonts_sc/SourceHanSansCN-Bold.otf`。渲染器会拒绝非真实字重（`FontStyle` 未被字体支持时 `exit 2`）。

语言页标题的位置/样式校验：脚本会打印实测行带，期望标题行带顶端 `1/90/179`、文字左边缘 `x=25`（与官方英文原图行带一致）；预览 PNG 写在 `tmp/ui/conf_lang_sc_preview.png`。
- 钩子/脚本解耦闸（`script/build_patch.py` + `verify_ui_sc.py` 内置）：钩子只允许「转发官方 + 注册子域 + `KAGLoadScript("sc_hook.tjs")`」；
  一旦 `LoadSysLangText` / `drawTextKinsokuRect` / `AddTrueTypeFont` 出现在钩子里即判失败（这类逻辑属于 `patch3.xp3` 的 `sc_hook.tjs`（归档根））。

## 12. 其它作（第 5 作，9-nine-NewEpisode）解包闸

与第 1 作并列的一套：参数 `resource/cx/profile_9nine_ep5.json`、密钥缓存 `resource/cx/keys_9nine_ep5.json`、库 `tool/cxdec_v2.py`、脚本 `script/unpack_ep5.py`（原理见 `doc/file-formats.md` §1.3）。

```powershell
# 全量只读校验（不落盘）
mamba run -n GalRev python script/unpack_ep5.py verify <data.xp3> <steam.xp3>
# 日常自检用单条/小包，别每次都跑全量（全量约 55 s）
mamba run -n GalRev python script/unpack_ep5.py verify <steam.xp3>
mamba run -n GalRev python script/unpack_ep5.py verify <data.xp3> --only bgimage/bg001a.png scn/e01a.txt.scn
```

期望（`data.xp3` + `steam.xp3` 共 1398 条，本机实测 ~55 s）：

| 判型 | 条数 | 判据 |
|---|---|---|
| png | 558 | 签名 + 全 chunk CRC + IDAT 完整 inflate；非隔行再核 `(w×channels×depth/8+1)×h` |
| tjs2 | 186 | `TJS2100\0` 头 + `tool/tjs2.py` 完整解析 |
| ogg | 326 | `OggS` |
| psb | 77 | 23 `scn` + 54 `pimg`，`PSB\0` |
| tlg | 17 | `TLG` |
| font | 7 | `00 01 00 00` / `OTTO` |
| amv | 4 | `AJPM` |
| text | 223 | 加扰文本解扰成功，或 UTF-8 / cp932 可解码（`rule` 外的 `.txt` 是 Shift-JIS） |
| **BAD** | **0** | 出现任何 `* BAD` 即判失败 |

密钥闸：缓存命中时不需要 exe；缓存缺条目时用 `keys` 子命令调插件本体重算并写回缓存（`mamba run -n GalRev python script/unpack_ep5.py keys <nine_newEP.exe> <xp3...>`），重算后仍要跑一遍 `verify` 且 BAD = 0。

打包往返闸（`script/pack_ep5.py`）：

```powershell
mamba run -n GalRev python script/pack_ep5.py <out.xp3> <srcdir> --exe <nine_newEP.exe>
```

一次性全量打包与「同一内容重打包」都要通过：

1. 回读产物：重新解析 → 逐条解密 → 与输入明文**逐字节一致**（脚本内置，不通过即退出码 1）；
2. 索引里每条 `adlr` == `adler32(明文)`，且条目带加密标记（`info.flags & 0x80000000`）；
3. 产物再过一遍 `verify`，判型全 ok、`* BAD` = 0（本机实测：5 条样例，含 `.png`/`.scn`/加扰文本）；
4. 改过内容（新 `adlr` → 新密钥）的样例必须能在只给 `--exe` 的情况下自动补算并通过 1–3。

## 13. 民汉补丁（EVB）解包闸 + TLG 解码闸

民汉补丁不是 XP3，是 Enigma Virtual Box（`doc/file-formats.md` §6）。工具：`tool/evb.py`、`tool/tlg.py`、`tool/pimg.py`；脚本 `script/unpack_evb.py`。

```powershell
# 列目录（不落盘）
mamba run -n GalRev python script/unpack_evb.py list <nine_new_chs.exe> <chsdata.pck> <update.pck>
# 提取（*.tlg 解成 PNG，幂等：已存在且大小一致就跳过）
mamba run -n GalRev python script/unpack_evb.py extract <pkg> <outdir> --png
```

判据（任一不过即失败）：

1. **EVB 节点数**：第 5 作 `nine_new_chs.exe` = 130 文件 / 18 目录（魔数 `0x435cce`）；第 4 作
   `chsdata.pck` = 479 文件 / 22 目录（魔数 0）、`update.pck` = 54 文件、两个 `*.exe` = 0 文件（空包）。
2. **全量哈希对拍**：与 `<GalRev 知识库>/../evbunpack`（或任一份 `evbunpack` 检出）的提取结果**逐文件 sha256 一致**（3 包 650 文件）。
   注意参考实现要求 fd 停在魔数处（偏移含魔数），传切过片的 BytesIO 会全错。
3. **提取幂等**：`extract` 重跑一次必须「写出 0 个，跳过 N 个」。
4. **TLG 解码**：`tool/tlg.py decode()` 与 GARbro `TlgFormat.Read` **逐像素一致** —— 跨两作 16 张跨页样本 RGBA 全字节相等 16/16，覆盖 TLG6 与「外壳 + TLG5」两种形态。重合判据是**全字节相等**，不是「看起来对」（块状色斑这类系统性错误肉眼容易放过）。
5. **压缩条目必须报错**：`stored_size != original_size` 的条目要抛 `EvbError` 并说明"未实现 aPLib"，
   不允许静默跳过（两个作的真实包压缩条目数都应为 0）。
6. **pimg v2 往返**：`resource/ui_sc/uipsd/sc/*_sc.pimg` 20 张 v2 容器，
   `replace_resources({})` 与「逐 chunk 原样替换」都必须与原文件**逐字节一致**（20/20）。

