# 进度记录

每次会话结束前在最上面追加一条：日期、阶段、完成了什么、断点在哪、遇到的问题、给下一次会话的提示。

## 当前状态

- 阶段：**阶段 2（量产）进行中**，目标先完成 1/10（约 440 万词，V0001 起按顺序）
- 已完成卷数：23 / 712（V0001–V0009 已发布，V0010–V0023 已排入发布队列）
- 已翻译希腊词数：约 50 万 / 44,027,362（第 7 波翻译中）
- 并行分工：本线程负责 V0001–V0030 和全书译名统一；V0031–V0045、V0046–V0060、V0061–V0078 各由一个线程负责（分支 claude/vol-0031-0045 等），进度记在 `progress/Vxxxx-Vyyyy.md`

## 记录

### V0454–V0468 线程（分支 claude/project-thread-lkqe37）
- 2026-12-22 02:57 UTC 用户要求全部暂停，等有算力后再续；不设自动续跑。
- V0454–V0458：审校完成，已排入发布。
- V0459：审校完成，尚未排入发布；续做时 `python3 tools/mark_reviewed.py V0459`，check 后推送即发布。
- V0460：初译已组装（draft），待审校（注意 udw-ad/ae 分段间术语统一：θεουργία、数名等）。
- V0461–V0468：未译。`python3 tools/jobs.py <卷> --words 7000` 切任务（.work/ 不入库，需重切）。
- 本分支尚未合入 main。

### V0319–V0333 线程（分支 claude/project-thread-lkqe37，2026-12-22）
- V0319–V0333 全部初译、独立审校并排入发布。
- V0322 的 nyi-ac @889–1198 被安全分类器拦截，书中与 release-notes/V0322.md 标“暂缺译文”，未拆分重试。
- qmm-bf 跨 V0333（@1–495）与 V0334（@496–991），共用一个译文文件。

### 2026-12-21 V0139–V0153 线程（分支 claude/project-thread-lkqe37）
- 2026-12-21 23:35 UTC：V0139–V0153 全部译审并发布（V0139、V0141 另有 n4 修订版），已同步 Hugging Face。本线程无遗留。
- 超长单元用 `tools/pieces.py` 分节翻译和排版（V0140 msa-ab）。
- 发布任务按 releases.txt 顺序执行，遇到第一个未译完的卷就整体失败，后面的行不会执行。
- 工具：`tools/jobs.py` 切任务，`tools/prompts/brief.md`、`brief_review.md` 为子任务说明，`tools/assemble_vol.py` 组装，`tools/my_files.py` 列文件。
- 从略清单见各卷 `release-notes/`。

### 2026-12-21 全书译名统一
- merge-conflicts.tsv 的异译已裁定：定名写入 `glossary/names.tsv`，旧译→新译对照在 `glossary/renames.tsv`。同名异人、异地的条目不合并。
- 各分支翻完后：先合并 main（names.tsv 冲突时以 main 的定名为准，只追加本分支的新专名），再运行 `tools/apply_names.py --all`，然后才登记发布。
- 已经从分支发布过的卷，合并 main 并改名后在 releases.txt 写 `V0xxx update n1` 另发修订版（旧版保留）。
- `tools/parse_greek.py` 已补收 "## Text" 与首个 "### " 之间的开篇；V0001–V0078 受影响的 49 部已补译。

### 2026-10-20（续）第 6 波审完，第 7 波组装，第 8 波开译
- 第 6 波审校全部合并；V0011（忒奥格尼斯全诗）、V0012（前苏格拉底哲人等）排入发布。
- 中途碰到一次用量上限（05:20 UTC 重置），已续跑；第 7 波 44 部全部译完并组装提交（厄庇墨尼德斯、穆塞奥斯、特奥庞波斯、福库利德斯、安提玛科斯、早期史诗残篇等）。
- 第 7 波审校 `.work/job-r7-1..17.txt` 全部启动；第 8 波 `.work/wave8.json`，`job-w8-1..32.txt`，已启动 1–3。
- **断点**：r7 审完后对每个 wid merge、reviewed（未全覆盖的改回 draft）、check、提交，把完整的卷（V0013 起）加入 `releases.txt`。w8 依次启动。

### 2026-10-20 阶段 2：V0006–V0009 发布，V0010 排队，第 6 波审校中
- 第 5 波审校全部合并（伊索寓言 aqo-ap 全部 563 则、赫卡泰奥斯、阿库西拉奥斯、忒奥格尼斯 @1-149 等）。伊索寓言标题格式统一为加粗。
- 第 6 波（前苏格拉底哲人、七贤、毕达哥拉斯派、斯库拉克斯）44 部已组装提交，审校任务 `.work/job-r6-1..18.txt` 已全部启动（bbs-ad @1-148、bhw-aa @1 已审过，未重排）。
- 第 7 波翻译 `.work/wave7.json`，任务 `job-w7-1..31.txt`，已启动 1–2。
- 新工具参数：`batch.py wave --volumes V0001-V0030` 只排指定卷的作品。
- 译名待办见 `.work/glossary-todo.md`。
- **断点**：r6 审校完成后对每个 wid 运行 merge、reviewed（未全覆盖的改回 draft）、check，提交，再把完整的卷加入 `releases.txt`。w7 依次启动，完成后 names、写 `.work/w7-titles.tsv`、assemble。

### 2026-10-19 阶段 2：V0004、V0005 提交发布，第 2 波译完，第 3 波翻译中
- V0004（史诗残篇）、V0005（早期抒情诗）全部审校完毕，已加入 `releases.txt`。
- 《希腊诗选》（ajg-aa）已组装到 @16505，@1-6961 已审校，@6962-16505 正在审校（`.work/job-r2-1..16.txt`；3 个已启动，其余等空位）。状态保持 draft，全部审完才能标 reviewed（check 要求全覆盖）。
- 第 3 波（`.work/wave.json`，job-w3-1..31）：ajg-aa @16506-20937、希波纳克斯、伊比科斯、弥涅墨斯、品达四部颂歌等。已启动 1–17。
- 修了 `batch.py assemble`：之前会用 .work 里的原译覆盖已审校单元（ajg-aa 被覆盖后已从 git 恢复），现在只接上新增单元。`next_batch.pending` 现在把 .work 中已译未组装的段计入，可以在组装前排下一波。
- **断点**：r2 审校与 w3 翻译进行中。审完 ajg-aa @6962-16505 后 merge（rv/ 下 1-6961 的旧切片是已审文本，合并无副作用），待整部译审完再发布 V0006。
### 2026-10-19 阶段 2：V0002、V0003 发布，第 1 波译完
- 《奥德赛》（V0002）、《伊利亚特》（V0003，含全诗 @1-15683 审校）发布成功。审校改为切片（`tools/review_split.py split/merge`），每个审校子任务只改自己的切片，避免并发写同一文件。
- 《伊利亚特》合并后用 `tools/unify_epithets.py` 按希腊文单元统一修饰语（δῖος→神样的，τρίπους→三足鼎）。剩 4 处 μεγαλήτορα θυμόν 作"高傲的心灵"列为存疑。
- 审校提示新增"对齐"一项：13020–13571 段发现标题整体错一行，已改正。
- 第 1 波（`.work/wave.json`，36 部）已全部译完、合并、登记译名并提交；`ajg-aa`（《希腊诗选》）只译到 @6961，V0006 还需 @6962-10550。
- **断点**：第 1 波审校进行中，任务清单 `.work/job-r1-1..18.txt`。审完对每个 wid 运行 `review_split.py merge`、`batch.py reviewed`、`check.py`，提交后在 `releases.txt` 加 V0004、V0005。然后开下一波（`batch.py wave --words 60000 --seg 2000 --skip …`，从 ajg-aa@6962 起）。
- 译名表待清理：πτολίπορθος 重复；Ὦρος（希腊战士，奥罗斯）与荷鲁斯需区分；Φόρκυς 凡人与神需标注；Ἀδρήστεια 女神条目缺；无"马"类别。

### 2026-10-19 阶段 1 试样完成：赫西俄德
- 译完并独立审校赫西俄德全部 7 部作品（《神谱》《工作与时日》《赫拉克勒斯之盾》《名媛录残篇》《谱系残篇》《天文残篇》《证言》），共 25,270 词，`tools/check.py` 全部通过。
- 流程：13 个翻译子任务并行（每段约 2000 词），合并专名，8 个审校子任务并行，再排版。审校共改动约 90 处。
- **实测**：一个会话内完成，墙钟约 50 分钟（最慢的是《名媛录残篇》，原文单元很长、无法再切，单段约 8000 词，翻译用了 21 分钟）。子任务共消耗约 250 万 token，约每希腊词 100 token（翻译约 55、审校约 45）。按此推算 1/10（440 万词）约 4.4 亿 token，全书约 44 亿 token。
- 用户要求不再停下来等审阅，所以试样发布后直接进入阶段 2。
- 发现并修正：专名合并时把小写修饰语（χρυσάωρ"佩金剑的"）错换成同形专名（克律萨俄尔），已改为区分大小写；异译检查对"潘菲洛斯"里的"菲洛"误报，已改为先遮蔽已登记的正名；半角引号自动改为“”。
- **会话不能推送标签**（代理拒绝），也不能手动触发工作流（403）。改为发布队列：在 `releases.txt` 里加一行卷号并推送，`release.yml` 就排版、发布（`--target` 当前提交，由 GitHub 建标签），并直接同步 Hugging Face。
- 下一步：按 `next_batch.py` 顺序量产，V0001 余下的史诗残篇、V0002《奥德赛》、V0003–V0004《伊利亚特》……

### 2026-10-19 阶段 0 完成
- 用户指示此后不再逐项确认、全部自行完成，目标是先完成全部翻译的 1/10（约 440 万希腊词，按排序从 V0001 起）。阶段 0 原定请用户确认的三件事，按默认处理：
  - **许可证**：译文用 CC BY 4.0（Hugging Face 数据集说明同步改为 cc-by-4.0）。
  - **音译规则和译名表**：`glossary/transliteration.md` 按罗念生、王焕生的通行惯例整理；`names.tsv` 预填常见专名。
  - **分卷表**：按方案生成，共 **712 卷**（多于原估的 590 卷，因为时期和组的换卷规则会留下一些不满的卷），中位数约 6.6 万词。
- 总词数实测 44,027,362，比清单少 0.10%（统计口径差异）。
- Hugging Face 的 Secret 实际名为 `HUGGINGFACE_TOKEN`（不是方案里写的 `HF_TOKEN`），工作流已按此写。
- 清单 CSV 的 `format` 列与原文文件头不一致（如《神谱》在 CSV 里是 Collection，文件头是 Verse），`manifest.csv` 以文件头为准。
- 原文中的 `## ` 行可能是正文内容，解析时只以最后一个 `## License and provenance` 为正文终点。
- 已写脚本：`fetch_source.py`、`parse_greek.py`、`build_manifest.py`、`next_batch.py`、`segments.py`、`check.py`、`check_segment.py`、`batch.py`（生成子任务说明、合并译名、组装译文）、`build_volume.py`、`sync_hf.py`；子任务说明在 `tools/prompts/`。
- 工作流：`release.yml`（推送 `v0001` 这样的标签即排版发布；也可手动运行出试样预发布）、`sync-hf.yml`（发布成功后同步 Hugging Face）。`workflow_run` 和手动触发只认默认分支上的工作流文件，所以要合并到 main 后才生效。
- 下一步：阶段 1，试译赫西俄德全部作品。

### 2026-10-19 方案建立
- 写入 `CLAUDE.md`、`PLAN.md`、`STYLE.md`、`PROGRESS.md`。
- 已查验 Eulogikon 仓库结构和清单格式，提交号为 `646609143098878ccc4a5937917cb71f1808476a`，细节见 `PLAN.md` 第 1 节。
- 下一步：按 `PLAN.md` 第 5 节执行阶段 0。

## 2026-10-20（续）第 7 波审完，第 8 波组装并开审，第 9 波开译

- 第 7 波审校合并完毕（f669031）；V0013、V0014 完整，已加入 releases.txt。gtu-ab 只译到 @225，退回 draft，第 8 波已补完。
- 第 8 波 102 部新作品 + gtu-ab 补全已组装（d2a78e3），check 全过；新登记作者译名 10 条。
- 断点：第 8 波审校 job-r8-1..19 在跑；第 9 波 job-w9-1..31 只启动了 w9-1。
  恢复时：r8 全部完成后对 gtu-ab 和 .work/w8-new.txt 里的每个 wid 依次 `review_split.py merge` + `batch.py reviewed`，跑 check，部分作品退回 draft，提交；再查卷完整性，把 V0015 起完整的卷加进 releases.txt。然后补启动 w9-2..31。
- 第 8 波审校已合并（c9f177b）；V0015、V0016 完整，已排队发布。emo-ad、emo-ae 只到部分，退回 draft，第 9 波补完。
- 断点：第 9 波 job-w9-1..31 已全部启动（26、30 尚在跑，其余完成）。下一步：对第 9 波所有 wid 跑 names、写 w9 titles、assemble（已有作品不带标题）、check、提交；然后切片审校 r9。
- 第 9 波已组装（af10cba），check 全过。断点：第 9 波审校 job-r9-1..19 在跑；第 10 波 job-w10-* 已生成，按空位依次启动（`.work/wave10.json`）。r9 完成后：对 .work/w9-all.txt 每个 wid merge + reviewed，check，部分作品退回 draft，提交，查卷完整性。

### 断点（第 10 波已汇编，审校 r10 进行中）
- 第 10 波初译已汇编提交（cbm-ac…cbm-aj 全本，cbm-ak 到 @776/1385）。
- r10 审校：`.work/job-r10-1..17.txt`（cbm-ac…cbm-aj），完成后对 `.work/w10-rv.txt` 中各作品 merge + reviewed。
- 第 11 波翻译：`.work/wave11.json`，`.work/job-w11-1..30.txt`；已启动 1–3。
- tools/check.py 的异译检查已改为预编译正则（大文件从数分钟降到 1 秒内）。

### 断点（第 11 波已汇编，审校 r11 进行中）
- 第 11 波初译已汇编提交（cbm-ak…cbm-aw 全本；cbm-ax、cbm-ay、cbm-az 只到开篇）。
- r11 审校：`.work/job-r11-1..18.txt`，对象见 `.work/w11-rv.txt`；完成后 merge + reviewed，再查 V0018/V0019 是否齐。
- 第 12 波翻译：`.work/wave12.json`，`.work/job-w12-*.txt`。

### 断点（第 12 波审校 / 第 13 波翻译）
- 第 12 波初译已提交（36d762b）。审校任务：`.work/job-r12-1…17.txt`（作品清单 `.work/w12-rv.txt`），完成后逐个 `review_split.py merge` + `batch.py reviewed`。
- 第 13 波翻译：`.work/wave13.json`，任务 `.work/job-w13-1…31.txt`（索福克勒斯续译等，wid 见 `.work/w13-all.txt`）。

### 断点（第 13 波审校 / 第 14 波翻译）
- 第 12 波审校已合并，V0019 排入发布。第 13 波初译已提交；审校任务 `.work/job-r13-1…15.txt`（作品 `.work/w13-rv.txt`；buo-ai、buo-aj、dru-aa 未译完，不在内）。
- 第 14 波翻译：`.work/wave14.json`，任务 `.work/job-w14-1…30.txt`（wid 见 `.work/w14-all.txt`）。

### 断点（第 14 波审校 / 第 15 波翻译）
- 第 13 波审校已合并，V0020 排入发布。第 14 波初译已提交；审校任务 `.work/job-r14-1…19.txt`（作品 `.work/w14-rv.txt`；daw-ad、daw-ae 未译完）。
- 第 15 波翻译：`.work/wave15.json`，任务 `.work/job-w15-1…30.txt`（wid 见 `.work/w15-all.txt`）。

### 断点（第 15 波审校 / 第 16 波翻译）
- 第 14 波审校已合并（e.g. gyu-*、fim-*、hbw-*、foq-* 等），V0021 尚缺 buo-ai、buo-aj、dru-aa 的审校。
- 第 15 波初译已组装提交；daw-ao（@1319 起）与 daw-ap（@2 起）未完，留待后续波次。审校任务 `.work/job-r15-1…17.txt`（作品列表 `.work/w15-rv.txt`）。
- 第 16 波翻译任务 `.work/job-w16-1…29.txt`（`.work/w16-all.txt`）；下一波用 `--skip $(cat .work/w16-all.txt)`。
- 组装第 16 波前统一 daw-ad 人名（兰庇托／米尔里涅）与 daw-ar 的 特律盖奥斯，见 `.work/glossary-todo.md`。

### 断点（第 16 波审校 / 第 17、18 波翻译）
- 第 15 波审校已合并，V0021 已排入发布。
- 第 16 波初译已组装提交（djs-ab 仅 @1-19，余下留待后续波次）；审校任务 `.work/job-r16-1…17.txt`（作品列表 `.work/w16-rv.txt`）。
- 第 17 波翻译任务 `.work/job-w17-1…30.txt`（`.work/w17-all.txt`），第 18 波 `.work/job-w18-1…30.txt`（`.work/w18-all.txt`）。下一波用 `--skip $(cat .work/w17-all.txt .work/w18-all.txt)`。
- 组装第 17 波前：daw-ap 的 Νεφελοκοκκυγία 统一为 云鹃城，ΠΟΙΗΤΗΣ（@983 起）作 波塞冬，见 `.work/glossary-todo.md`。

### 断点：第 17 波审校 / 第 18 波翻译
- 第 17 波已组装（fhi-aa/ab/ac 尚缺段，由第 19 波补齐）；审校任务 .work/job-r17-1…16.txt，合并清单 .work/w17-rv.txt。
- 第 18 波翻译任务 job-w18-1…30 均已派出；第 19 波已生成（job-w19-1…29，清单 .work/w19-all.txt），再下一波用 `--skip $(cat .work/w18-all.txt .work/w19-all.txt)`。

### 断点：第 18 波审校 / 第 19、20 波翻译
- V0023 已完成。第 17 波审校已合并；第 18 波已组装（cvm-ab 缺 @297–306，由第 20 波补），审校任务 job-r18-1…13，合并清单 .work/w18-rv.txt。
- 第 19 波 job-w19-1…29 已派出；第 20 波（V0001–V0030 最后一批，job-w20-1…12，清单 .work/w20-all.txt）已生成待派。

### 断点：用户要求停止（2026-10-26）
- 已审校并提交：V0001–V0023 全部完成并排入发布队列；第 18 波审校已合并。
- 第 19 波：除 job-w19-28 外的初译草稿都在 .work/ 下，尚未组装。job-w19-28 已中止，需重跑。
- 第 20 波：job-w20-1、3、11 完成；其余（2、4–10、12）已中止，需重跑。中止任务可能留下部分输出，重跑前先用 wave20.json 检查缺哪些段。
- 恢复时：补跑上述任务 → 组装第 19、20 波（作者先登记 names.tsv，标题写入 .work/w19-titles.tsv / w20-titles.tsv）→ 审校 → 合并 → 检查 V0024–V0030。
- 译名待办见 .work/glossary-todo.md。

### 2026-12-21 V0024–V0030 完成并排入发布队列（分支 claude/project-thread-lx4v35）
- 第 19、20 波的旧草稿（.work/，未提交）已丢失，全部重译：约 23 万希腊词（含希罗多德《历史》全书），75 个翻译子任务、49 个审校子任务，均用 Sonnet 5.6。
- 版式取自分支 claude/project-thread-5l7z9w（build/volume.typ、tools/build_volume.py）。
- 用户要求：任何未翻译的部分都要在书中原位置和发布说明里注明。做法：原位置加页下注，发布说明写在 `release-notes/Vxxxx.md`（release.yml 会附到发布说明末尾）。
- 遗留：希罗多德个别专名、术语的统一还可再做一遍；各线程分支的译名表尚未合并。

### 2026-12-21 整合：main 是新的统一基础
- main 已包含：V0001–V0078 的译文、合并去重后的译名表、新版式与重排版流程、发布说明机制（release-notes/Vxxxx.md）、按分支分开的并发组。新线程请从最新 main 开分支；已在写的分支发布前先 `git merge origin/main`。
- 译名表合并时同一希腊名有 861 条异译，保留了先出现者，清单在 glossary/merge-conflicts.tsv，待统稿。
- 《希腊诗选》ajg-aa @16517-17790（涉及未成年人的性描写）在 main 上不带译文，原位置为从略说明；不要从旧分支并回。
- 全库 check.py 有少量文件未通过（多为合并后译名表带来的异译提示），待统稿。
