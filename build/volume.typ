// 希腊文—中文对照卷排版模板。数据由 tools/build_volume.py 生成的 JSON 提供：
//   typst compile --input data=<相对路径> build/volume.typ out.pdf
#let data = json(sys.inputs.at("data", default: "data.json"))

#let zh-font = ("Noto Serif CJK SC",)
#let grc-font = ("GFS Didot", "GFS Porson", "Noto Serif CJK SC")
#let accent = rgb("#7a2e1d")
#let muted = luma(105)

// 两栏共用固定的行框和行距，使左右基线逐行对齐。
#let line-top = 9.6pt
#let line-bottom = -3pt
#let line-lead = 2.6pt

// 当前页所属作品（页眉用）：本页第一个开篇的作品优先，否则取此前最后一个。
#let running-work() = {
  let here-page = here().page()
  let all = query(<work>)
  let before = all.filter(m => m.location().page() < here-page)
  let on = all.filter(m => m.location().page() == here-page)
  if before.len() > 0 { before.last().value } else if on.len() > 0 { on.first().value }
}

#set document(title: data.volume + " " + data.title, author: "Claude (AI)")
#set page(
  width: 176mm, height: 250mm,
  margin: (inside: 16mm, outside: 12mm, top: 21mm, bottom: 19mm),
  header: context {
    let p = here().page()
    let body = query(<body-start>)
    if body.len() > 0 and p >= body.first().location().page() {
      set text(size: 7.5pt, fill: muted)
      if calc.even(p) [#data.volume　#data.title] else {
        h(1fr)
        let w = running-work()
        let back = query(<back-start>).filter(m => m.location().page() <= p)
        if back.len() > 0 { back.last().value } else if w != none { w }
      }
      v(-5pt); line(length: 100%, stroke: 0.3pt + luma(175))
    }
  },
  footer: context {
    let p = here().page()
    if p > 2 {
      set text(size: 8pt, fill: muted)
      align(if calc.even(p) { left } else { right }, counter(page).display())
    }
  },
)
#set text(font: zh-font, size: 9.5pt, lang: "zh", region: "cn")
#set par(leading: 0.75em, justify: true)
#set footnote.entry(separator: line(length: 22%, stroke: 0.4pt + luma(150)), gap: 0.45em, clearance: 0.8em, indent: 0pt)
#show footnote.entry: set text(size: 7.5pt, fill: luma(55))
#show footnote.entry: set par(leading: 0.5em)
#show footnote: set text(fill: accent)
#show heading.where(level: 2): it => {
  set text(size: 11.5pt, weight: "bold")
  block(above: 1.4em, below: 0.9em, it.body)
}

// 诗体作品行长，字号略小，尽量让一行诗不折行。
#let grc-run(segs, verse) = {
  set text(font: grc-font, size: if verse { 8.8pt } else { 9.2pt }, lang: "el", top-edge: line-top, bottom-edge: line-bottom)
  set par(justify: false, leading: line-lead, spacing: line-lead, hanging-indent: 1.4em)
  for s in segs {
    if s.k == "t" { s.v }
    else if s.k == "br" { linebreak() }
    else if s.k == "vl" or s.k == "para" { parbreak() }
    else if s.k == "vn" { place(left, dx: -10mm, box(width: 7.5mm, align(right, text(size: 6.5pt, fill: muted, s.v)))) }
    else if s.k == "spk" { text(weight: "bold", size: 8.6pt, fill: accent)[#s.v] + h(0.4em) }
    else if s.k == "ln" { super(text(size: 6.5pt, fill: muted, s.v)) }
    else if s.k == "mk" { text(size: 7pt, fill: muted)[\[#s.v\]] }
  }
}

#let zh-run(r, verse) = {
  set text(size: if verse { 9pt } else { 9.4pt }, top-edge: line-top, bottom-edge: line-bottom)
  set par(justify: true, leading: line-lead, spacing: line-lead, first-line-indent: 0pt)
  if r.anchor != "" [#metadata(none)#label(r.anchor)]
  for (i, para) in r.zh.split("\n").filter(l => l.trim() != "").enumerate() {
    if i > 0 { parbreak() }
    para
  }
  for (i, n) in r.notes.enumerate() {
    if i > 0 { super(text(size: 6pt, fill: accent)[,]) }
    footnote(n)
  }
}

#let range-of(w) = if w.range != "" [（#w.range）]

// 按作者把相邻作品归组
#let groups = {
  let out = ()
  for (i, w) in data.works.enumerate() {
    if out.len() > 0 and out.last().author == w.author_zh { out.last().works.push((i, w)) }
    else { out.push((author: w.author_zh, grc: w.author_grc, works: ((i, w),))) }
  }
  out
}
#let authors = data.works.map(w => w.author_zh).dedup()

// ---------- 封面 ----------
#page(header: none, footer: none, margin: 14mm)[
  #rect(width: 100%, height: 100%, stroke: 1.2pt + accent, inset: 2.2mm)[
    #rect(width: 100%, height: 100%, stroke: 0.4pt + accent, inset: 8mm)[
      #set align(center)
      #set par(justify: false)
      #v(20mm)
      #text(size: 11pt, tracking: 0.3em, fill: accent)[#data.series]
      #v(20mm)
      #text(size: 23pt, weight: "bold")[#data.title]
      #v(7mm)
      #line(length: 24mm, stroke: 0.8pt + accent)
      #v(5mm)
      #text(size: 12pt, tracking: 0.15em)[#data.volume]
      #v(12mm)
      #text(size: 9.5pt, fill: luma(60))[#authors.slice(0, calc.min(8, authors.len())).join("　")#if authors.len() > 8 [　等]]
      #v(1fr)
      #text(size: 8.5pt, fill: muted)[希腊文—中文对照　·　AI 翻译、AI 审校]
      #v(6mm)
    ]
  ]
]

// ---------- 扉页：所收作品 ----------
#page(header: none, footer: none)[
  #v(6mm)
  #align(center, text(size: 14pt, weight: "bold")[#data.title])
  #v(1mm)
  #align(center, text(fill: muted)[#data.volume　#data.period_zh;时期　·　本卷所收作品])
  #v(7mm)
  #set par(justify: false, leading: 0.6em)
  #for g in groups {
    block(below: 1em, width: 100%)[
      *#g.author* #h(0.6em) #text(font: grc-font, size: 9pt, fill: muted, g.grc) \
      #text(size: 8.8pt, g.works.map(((i, w)) => [《#w.title_zh》#range-of(w)]).join())
    ]
  }
]

// ---------- 说明 ----------
#pagebreak(weak: true)
#[
  #show heading.where(level: 1): it => block(below: 1.4em, text(size: 15pt, it.body))
  = 说明
]
== 凡例
+ 本卷为希腊文—中文对照本。左栏为希腊原文，右栏为中文译文，按对齐单元逐段对照；诗行与对话在原文、译文行数一致处逐行对齐。页边数字为原文单元的原有编号，诗行每五行标注一次。
+ 原文与译文的对齐单元由译者划定：诗歌可数行合为一个单元，以便按完整句子翻译；散文通常一节对应一节。
+ 译文中〔　〕内的文字为译者为语法通顺所补，或标示存疑之处；"……"表示原文缺文、残损或中断；"〔残〕"对应原文的残损标记。
+ 专名以本项目译名表（glossary/names.tsv）为准；关键术语在每部作品中首次出现时括注希腊文。注释排在页下，卷末附专名索引（所标数字为本书页码）。
+ 原文中的整理者符号（如 [ ] 〈 〉 † 等）照录原文，不作改动。

== 底本
#if data.at("extra_sources", default: none) == none [
希腊原文取自 Eulogikon 开放语料（#link("https://github.com/eulogikon/ancient-greek-texts")），固定提交 #raw(data.source_commit)。原文为公有领域（Public Domain Mark 1.0），Eulogikon 项目的元数据以 CC0 发布。本卷未改动希腊原文；原文可疑之处见审校记录。
] else [
本卷希腊原文取自 Open Greek Corpus 开放语料（#link("https://github.com/open-greek/open-greek-corpus")），固定提交 #raw(data.extra_commit)。原文均为古代或中世纪作品；数字版本按各自许可使用，须署名的在此署名，CC BY-SA 部分的希腊文以同一许可分享。本卷未改动希腊文字，仅合并或切分段落；原文由 OCR 识别的部分可能有误，可疑之处见审校记录。

#for line in data.extra_sources [- #line
]
]

== 翻译与审校声明
本卷译文由人工智能（Claude）直接从希腊原文译出，并由另一独立的人工智能审校流程逐单元复核#if data.human_reviewed [；其中部分内容经过人工校订，已在各篇篇首注明]。#if not data.human_reviewed [本卷*未经人工校订*。] 译文未参照任何受版权保护的现代中译本。欢迎指正：#link("https://github.com/yiyuanli939/37-Million/issues")。

译文以 #data.license 许可发布。

// ---------- 目录 ----------
#pagebreak(weak: true)
#block(below: 1.4em, text(size: 15pt, weight: "bold")[目录])
#let toc-line(target, body, indent: 0pt) = context {
  let found = query(target)
  if found.len() > 0 {
    let loc = found.first().location()
    block(above: 0.55em, below: 0.55em, inset: (left: indent), link(loc)[#body #box(width: 1fr, inset: (x: 3pt), repeat(text(fill: luma(170))[.], gap: 3pt)) #counter(page).at(loc).first()])
  }
}
#for g in groups {
  block(above: 1.1em, below: 0.6em, sticky: true, text(weight: "bold", g.author))
  for (i, w) in g.works {
    toc-line(label("w" + str(i)), [《#w.title_zh》#range-of(w)], indent: 1.5em)
    for o in w.omitted { block(above: 0.4em, below: 0.5em, inset: (left: 2.5em), text(size: 8pt, fill: accent, o)) }
  }
}
#if data.index.len() > 0 { v(0.8em); toc-line(<back-start>, [*专名索引*]) }

// ---------- 正文 ----------
#pagebreak(weak: true)
#[#metadata(none) <body-start>]
#for (i, w) in data.works.enumerate() {
  // 书签用标题（不直接显示其默认样式）
  show heading.where(level: 1): it => {
    set align(center)
    set par(justify: false, leading: 0.55em)
    text(size: 9pt, weight: "regular", fill: accent, tracking: 0.1em, w.author_zh)
    v(-3pt)
    text(size: 14pt, weight: "bold")[《#w.title_zh》#range-of(w)]
  }
  block(above: if i == 0 { 0pt } else { 26pt }, below: 14pt, width: 100%, breakable: false, sticky: true)[
    #metadata(w.author_zh + "《" + w.title_zh + "》") <work>
    #metadata(none)#label("w" + str(i))
    #heading(level: 1, bookmarked: true)[#w.author_zh《#w.title_zh》]
    #align(center)[
      #v(-4pt)
      #text(font: grc-font, size: 9.8pt)[#w.author_grc · #w.title_grc] \
      #text(size: 7pt, fill: muted)[#w.author_en, _#w.title_en _ · #raw(w.eul_wid) · #w.status_zh]
      #v(-3pt)
      #line(length: 18mm, stroke: 0.6pt + accent)
    ]
  ]
  // 每个对齐行单独成一个 grid：整张大表会让页下注的排版无法收敛（内存耗尽）。
  set block(spacing: 0pt)
  for r in w.rows {
    let pad = if r.start { 3.2pt } else { 0.3pt }
    grid(
      columns: (7.5mm, if w.verse { 1.08fr } else { 1.12fr }, 1fr),
      stroke: (x, y) => if x == 2 { (left: 0.3pt + luma(205)) },
      inset: (x, y) => (left: if x == 0 { 0pt } else if x == 1 { 5pt } else { 6pt }, right: if x == 0 { 1pt } else if x == 2 { 0pt } else { 4pt }, top: pad, bottom: 0.3pt),
      align(right, {
        set text(size: 6.5pt, fill: muted, top-edge: line-top, bottom-edge: line-bottom)
        r.margin.join("\n")
      }),
      grc-run(r.grc, w.verse),
      zh-run(r, w.verse),
    )
  }
}

// ---------- 卷末 ----------
#if data.index.len() > 0 {
  pagebreak(weak: true)
  [#metadata("专名索引") <back-start>]
  block(below: 1.2em)[
    #heading(level: 1)[专名索引]
  ]
  set text(size: 8pt)
  set par(justify: false, leading: 0.5em, spacing: 0.55em, hanging-indent: 1.5em)
  columns(2, gutter: 8mm, context {
    for e in data.index {
      let pages = e.at.map(a => counter(page).at(locate(label(a))).first()).dedup()
      let shown = pages.slice(0, calc.min(12, pages.len())).map(str).join(", ")
      [#e.zh #h(0.4em) #text(font: grc-font, fill: luma(80), e.grc) #h(0.6em) #shown#if pages.len() > 12 [ 等]]
      parbreak()
    }
  })
}
