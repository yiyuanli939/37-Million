#!/usr/bin/env python3
"""排出一卷的 PDF，并导出对齐数据（JSONL）。

  tools/build_volume.py V0007 [--out out/] [--allow-partial]

需要先用 tools/fetch_source.py 检出该卷的原文。
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from common import (GROUP_ZH, MANIFEST, PERIOD_ZH, ROOT, VOLUMES, parse_parts, read_csv, zh_path)
import omissions
import parse_greek
import pieces
import zh

SERIES = "古希腊文献希中对照全译"
OMITTED = "〔此处原诗为涉及未成年人的情色内容，本书从略。〕"
OMITTED_GENERIC = "〔此处内容本书从略。〕"
LICENSE = "CC BY 4.0（https://creativecommons.org/licenses/by/4.0/）"
MARK = re.compile(r"\[(para|bis|so|et|abrasum|spk_[^\]]*|ln_[^\]]*)\]")
# 不翻译、不收入的原文段落：{eul_wid: [(起, 止, 说明)]}。成书、对齐数据里原位置注明。
NOT_TRANSLATED = {
    "ajg-aa": [(16517, 17790, "《希腊诗选》中以少年为对象的情色诗集，涉及对未成年人的性描写")],
}


# 单元里只删去个别语句：{(eul_wid, 单元): (起句, 止句)}；止句为 None 表示删到单元末尾
SENTENCE_CUTS = {
    ("pyg-aa", 2): ("συμβαλὼν γὰρ", "προσεχώρησε μὲν τούτῳ, "),
    ("qya-ah", 107): ("«πρὸς αὐτὴν", "ἐξέκλινεν»"),
    ("qya-ah", 1152): ("μειρακίοις τε", "μειρακίοις τε"),
    ("qya-ah", 1213): ("τούτους φασὶ", "ἔδει. "),
    ("qya-ah", 1214): ("«† μίγνυνται", "θεμιτὸν εἶναι"),
    ("qya-ah", 1255): (None, None),
    ("qya-ah", 1485): [("κἂν ἀπὸ", "ὡς ἀξιοῦσί τινες"), ("ἐκινήθησαν", "ἀπάτῃ παραχθέντες")],
    ("qya-ah", 1852): (None, None),
    ("qya-ah", 1853): (None, None),
    ("qya-ah", 1854): [("τὸ βαλλάντιον", "συμπλοκῆς. "), ("οὐ μόνον ὡς", "ὡς ἐπιθυμίας), ")],
    ("qya-ah", 2422): ("οὐδὲ γὰρ", "μολεῖν, "),
    ("qya-ah", 2423): [("τὴν τοῦδε", "ἀνήρ. "), ("ταχὺς δὲ", "μοιχός.")],
    ("qya-ah", 2424): ("ὃ δ’ οὔτε", "ἐθόρνυτο. "),
    ("qya-ah", 3168): ("ὥσπερ παιδερασταῖς", "ὥσπερ παιδερασταῖς"),
    ("kpk-aa", 325): ("Ὁ τοῦ Σοφοκλέους Δημοφῶν", "αὐτὸς εἶχεν· "),
    ("kpk-aa", 330): ("Σοφοκλεῖ λαβὼν", "φίλτατε. "),
    ("mqw-aa", 5): ("Idem XIII: Καρύστιος", None),
    ("mqw-aa", 6): ("Ὡς δ’ Ἀλέξανδρος παρὰ Κρατέρῳ", "σὲ λυπήσει. "),
    ("mqw-aa", 10): ("παῖδάς τ’ ἐλευθέρους", "ὀφθεῖεν αὐτῷ.»"),
    ("imk-aa", 66): ("θηλυτέροις δ’ εὖτ’", None),
    ("imk-aa", 124): ("Ἑρμείας δ’ ἢν τοῖσιν", "κύπριδι κεῖνοι."),
    ("imk-aa", 166): ("τὴν δ’ ἰδίην ἀκμὴν", "ἀγαπήσει,"),
    ("leu-ab", 10): ("διαβαλλομένους 〈πρὸσ〉", "ὡς φιλόπαιδας."),
    ("klo-ac", 202): ("εἰ δὲ καὶ νέον ὡρικὸν", "καὶ τηλικοίδε ὄντες."),
    ("klo-ac", 489): ("τὴν ἡλικίαν ἀρτίπαις", "ὁ τράγος διδάσκει."),
    ("klo-ac", 546): ("Σωκλῆς δὲ ἄρα", "λιμῷ βιαιοτάτῳ."),
    ("lsq-aa", 13): ("κἀγὼ παιδοφιλήσω", "ἐπωφελεῖ."),
    ("kau-ab", 31): ("ἐρωτικῶς δὲ σχόντα", "τοῦ παιδὸς"),
    ("nkm-aa", 8): ("καὶ ἑπτὰ ἐτῶν", "ἐπιδιδόναι τῶι Ἀπόλλωνι,"),
    ("mia-ab", 7388): ("καὶ ὁ ἐπειγόμενος", None),
    ("mia-ab", 7389): ("κεστοῦ", "πολυλογεῖ."),
    ("mia-ab", 8370): ("παρελέξατο λάθρῃ", None),
    ("mia-ab", 9842): ("δ’ εἰσάμενος", "εὐνῇ."),
    ("ies-aa", 3): ("παιδαρίοις τε ἐχρῆτο", "εἶναι, "),
    ("ies-aa", 259): ("καὶ τοῖς παιδικοῖς", "ἀκωλύτως."),
    ("lea-aa", 37): ("Ποιεῖ δὲ καὶ πρὸς τὰ", "τῶν παιδῶν."),
    ("iso-ap", 39): ("μέμβλετο δ’ εἰσπνήλαις", "λάταγας"),
    ("iso-aa", 1): ("αἴθε γὰρ ὦ κούροισιν", "εὔανδρον ἔχοιτε"),
    ("msa-ab", 1): ("καὶ τοῦτο δὲ τῶν θρυλουμένων", "τοὺς νέους."),
    ("obu-aa", 59): [("οἱ δὲ Σάτυροι παρεισάγονται", "συνῶφθαι χρησίμην οὔσαν.")],
    ("ojw-ac", 48): [("ἄπελθε πρὸς Σωκράτη", "διαπαίζοντα αὐτοῦ τὴν ὥραν.")],
    ("ojw-ac", 59): [("ἐλήλυθεν μοιχός.", "δὸς αὐτῷ τὸ νόμισμα καὶ λάβε ὃ θέλεις.")],
    ("pcs-ao", 40): [("ἐπεὶ τὸν ἕτερον", "ἐπείρασε βιασάμενος")],
    ("pcs-ao", 42): [("ἐρασθεὶς Τηριδάτου", "ἐπιβουλεῦσαι διαμαρτήσας")],
    ("peq-aa", 118): [("μι[άν]αντα", "λ[έχος"), ("ἀλ λὰ καὶ αἰσχ[ύνας]", "εὐτυχῶς παιδοτροφήσαντι.")],
    ("qou-ab", 660): [("παρ’ ἐνίοις δὲ αὐτῶν", "συνάγουσαι γαμοῦνται")],
    ("qwc-aa", 48): [("Γῇ μιχθεὶς", "Γῇ μιχθεὶς")],
    ("qwc-aa", 53): [("καὶ ὅτι τὴν μητέρα Ῥέαν", "ἐξ ἧς παῖς Διόνυσος αὐτῷ")],
    ("qwc-aa", 98): [("καὶ γὰρ οὗτος τῇ θυγατρὶ", "ἐκδικηθῆναι")],
    ("qya-ac", 44): [("τῶν μετὰ τὴν τομὴν", "βεβιασμένων"), ("καὶ Διὸς πρὸς μητέρα", "ἀφροδίσιοι συμπλοκαὶ"), ("οὐκ οἶδ’ ὅ τι", "ἢ γυναικός")],
    ("qya-ac", 45): [("τιμωρίαν ψευδῆ", "ἐκτιννύων")],
    ("qya-ac", 46): [("μίγνυται δ’ αὖθις", "ὃς ἦν ἐλεγχθείς")],
    ("qya-ac", 99): [("τὰς δὲ πεντήκοντα", "γενόμενος παρθένων")],
    ("qya-ac", 142): [("πρὶν ἢ Χάρμον", "γενομένης ἐπιθυμίας")],
    ("qya-ac", 163): [("ἃς αἰσχρὰς ἠπίστατο", "συναγρυπνήσας ἐραστής")],
    ("qya-ag", 172): [("ἡβήσαντες δὲ ἀδελφαῖς", "συνουσίαν ἠσκημένοι")],
    ("qya-ag", 383): [("ὡς δὴ προὖπτον αὐτῶν", "τῆς ἐπιθυμίας μελῶν")],
    ("qya-ag", 385): [("καὶ τὰ μόρια ἐφέξει", "σαλευομένης ἐπιθυμίας")],
    ("qya-ag", 777): [("Ἀλλ’ οὐδὲ συνιᾶσιν", "ἀκρασίας ἐξουσία")],
}


def greek_of(wid, u):
    cuts = SENTENCE_CUTS.get((wid, u.seq))
    return cut_text(u.text, cuts) if cuts else u.text


def cut_text(text, cuts):
    for start, end in cuts if isinstance(cuts, list) else [cuts]:
        i = 0 if start is None else text.index(start)
        j = len(text) if end is None else text.index(end, i) + len(end)
        text = text[:i] + "〔原文从略〕 " + text[j:]
    return text


def split_greek(wid, u):
    """超长单元：按原文切节（保持与译文节次一致），切好后再删从略语句。"""
    cut = SENTENCE_CUTS.get((wid, u.seq))
    ps = pieces.pieces(u.text)
    if cut:
        assert any(cut[0] in p for p in ps), (wid, u.seq)
        ps = [cut_text(p, cut) if cut[0] in p else p for p in ps]
    return ps


STATUS_ZH = {"draft": "AI 初译，未审校", "reviewed": "AI 翻译、AI 审校",
             "human-reviewed": "AI 翻译、人工校订"}
NUM = "〇一二三四五六七八九十"


def zh_num(n):
    if n <= 10:
        return NUM[n]
    if n < 20:
        return "十" + (NUM[n - 10] if n > 10 else "")
    t, o = divmod(n, 10)
    return NUM[t] + "十" + (NUM[o] if o else "")


def segments(text, verse_join):
    segs, pos = [], 0
    text = text.replace("\n\n", "\n")
    for m in MARK.finditer(text):
        if m.start() > pos:
            segs += split_lines(text[pos:m.start()], verse_join)
        k = m.group(1)
        if k == "para":
            segs.append({"k": "para"})
        elif k.startswith("spk_"):
            segs.append({"k": "spk", "v": k[4:]})
        elif k.startswith("ln_"):
            segs.append({"k": "ln", "v": k[3:]})
        else:
            segs.append({"k": "mk", "v": k})
        pos = m.end()
    segs += split_lines(text[pos:], verse_join)
    return segs


def split_lines(t, verse_join):
    out = []
    for i, l in enumerate(t.split("\n")):
        if i:
            out.append({"k": "vl"} if verse_join else {"k": "t", "v": " "})
        if l:
            out.append({"k": "t", "v": l})
    return out


def margin_labels(units, verse, first):
    if not verse:
        return [units[0].label] if units else []
    out = []
    for i, u in enumerate(units):
        m = re.search(r"(\d+)\D*$", u.label)
        if (first and i == 0) or (m and int(m.group(1)) % 5 == 0) or not m:
            out.append(u.label)
        else:
            out.append("")
    while out and out[-1] == "":
        out.pop()
    return out


def split_at(segs, kind):
    """把 segments 按某类分隔符切开。"""
    out = [[]]
    for s in segs:
        if s["k"] == kind:
            out.append([])
        else:
            out[-1].append(s)
    return out


# 单元内部分语句从略：希腊原文从起语到止语（含两端）不排，译文与页下注见对应单元
UNIT_CUTS = {
    ("rhq-ap", 4978): [('ἐπεὶ ὅτι γε παιδικὰ τοῦ Τιβερίου ἐγεγόνει', 'ἁρμόζειν σφίσιν αὐτὸν ἐνόμισαν')],
    ("rhq-ap", 5180): [('καίπερ καὶ αὐτὸς Ἐαρίνου τινὸς εὐνούχου ἐρῶν,', 'καίπερ καὶ αὐτὸς Ἐαρίνου τινὸς εὐνούχου ἐρῶν,')],
    ("rhq-ap", 5198): [('καὶ πρὸς μειράκια', 'καὶ πρὸς μειράκια')],
    ("rhq-ap", 5267): [('καὶ οἶδα μὲν ὅτι', 'οὐδένα ἐλύπησεν')],
    ("rhq-ap", 5317): [('καλοῦ καὶ ὡραίου ὄντος καὶ διὰ τοῦτο τῷ Τραϊανῷ ᾠκειωμένου', 'καλοῦ καὶ ὡραίου ὄντος καὶ διὰ τοῦτο τῷ Τραϊανῷ ᾠκειωμένου')],
    ("rhq-ap", 5394): [('παιδικὰ δὲ αὐτοῦ ἐγεγόνει', 'παιδικὰ δὲ αὐτοῦ ἐγεγόνει')],
    ("rhq-ap", 5395): [('ἤτοι διὰ τὸν ἔρωτα αὐτοῦ ἢ', 'ἤτοι διὰ τὸν ἔρωτα αὐτοῦ ἢ')],
    ("rhq-ap", 5551): [('ἐχρῆτο δὲ καὶ αὐτῇ ταύτῃ καὶ τῇ τῆς κόρης μητρί', 'ἐχρῆτο δὲ καὶ αὐτῇ ταύτῃ καὶ τῇ τῆς κόρης μητρί')],
    ("rhq-ap", 5817): [('καὶ τοῖς μειρακίοις ταῖς τε κόραις οὐκ ἄνευ διαβολῆς χρώμενος', 'καὶ τοῖς μειρακίοις ταῖς τε κόραις οὐκ ἄνευ διαβολῆς χρώμενος')],
    ("rhq-ap", 5845): [('καὶ γὰρ καὶ γυναῖκας ᾔσχυνον', 'καὶ παῖδας ὕβριζον')],
    ("rhq-ap", 5958): [('ὧν μίαν αὐτός', 'πᾶσα αὐτῷ ἡ περὶ τὰ ἀφροδίσια ἰσχύς')],
    ("rhq-ap", 5981): [('καὶ παιδικὰ τοῦ Σαωτέρου ἐγεγόνει', 'καὶ παιδικὰ τοῦ Σαωτέρου ἐγεγόνει')],
    ("rhq-ap", 6182): [('Γορδίου ποτὲ παιδικὰ γενόμενον', 'Γορδίου ποτὲ παιδικὰ γενόμενον')],
    ("rlw-aa", 5): [
        ('οἷον τὸ τῶν μελιχρόων ἄνθος', 'καὶ γλουτῷ συμμέτρῳ καὶ μηρῷ'),
    ],
    ("rlw-aa", 20): [
        ('ἐρῶντες δὲ αὐτοῦ Σατύρων τις ἀγέλη', 'ἀπογεύσασθαι τοῦ πνεύματος'),
    ],
    ("rlw-aa", 30): [
        ('γλουτὸν καὶ στέρνα καὶ ὅσα περὶ γυμνοῦ', 'καλύπτει ἡ ἐσθὴς αὐτῇ κνήμῃ'),
    ],
    ("rlw-aa", 63): [
        ('μαζῶν τε οὐδ', 'ὥσπερ ἐν μειρακίῳ ἁπαλῷ,'),
    ],
    ("rjo-ab", 99): [
        ('φανερῶς τε τοῖς ἐρωμένοις', 'διαμαρτήσεται.'),
    ],
    ("rjo-ab", 128): [
        ('μειρακίου γοῦν καταθρασυνομένου', 'τὴν ὕβριν ἀπηλλάγη.'),
        ('πρὸς δὲ τὸν νεώτερον κεκραγότα', 'μή τι ὄπισθεν ἔχων λέληθας.'),
    ],
    ("rjo-af", 47): [
        ('πρὸς τὸ κεκοσμημένον μειράκιον πυθόμενόν τι', 'πότερον γυνή ἐστιν ἢ ἀνήρ.'),
    ],
    ("rjo-af", 48): [
        ('πρὸς τὸ καταιτιώμενον μειράκιον τὸ πλῆθος', 'τοῦ πασχητιῶντος περιφέρων.”'),
    ],
    ("rjo-af", 53): [
        ('Μειράκιον εὔμορφον ἀφυλάκτως ἰδὼν κοιμώμενον', 'μεταφρένῳ ἐν δόρυ πήξῃ.'),
    ],
    ("rjo-af", 60): [
        ('εὐμόρφῳ μειρακίῳ ἀπιόντι εἰς συμπόσιον', 'Εὐρυτίων δέ.'),
    ],
    ("rjo-af", 62): [
        ('περὶ παιδὸς πεπορνευκότος ἐρωτηθεὶς', 'ἔφη.'),
    ],
    ("rjo-af", 63): [
        ('Δείξαντος αὐτῷ παιδαρίου μάχαιραν', 'ἡ δὲ λαβὴ αἰσχρά'),
    ],
    ("rjo-af", 69): [
        ('πρὸς Διδύμωνα τὸν μοιχὸν ἰατρεύοντά ποτε', 'τὴν κόρην φθείρῃς.'),
    ],
    ("rjo-ag", 13): [
        ('παιδαρίοις τε ἐχρῆτο σπανίως', 'ἵνα μὴ δοκοίη μισογύνης εἶναι'),
    ],
    ("rjo-ag", 171): [
        ('εὐμόρφου μειρακίου εἰπόντος', 'αἱ δ’ ἀνάλογοι φωναὶ τὰ ἀνάλογα οὐ πάντως σημαίνουσι πράγματα.'),
    ],
}


def cut_greek(wid, units):
    """按 UNIT_CUTS 删去原文语句；起止语找不到就报错，不把该删的原文排出去。"""
    norm = lambda s: re.sub("[’ʼ'᾿]", "'", s)
    for u in units:
        for start, end in UNIT_CUTS.get((wid, u.seq), []):
            i = norm(u.text).find(norm(start))
            j = norm(u.text).find(norm(end), i) if i >= 0 else -1
            if j < 0:
                raise SystemExit(f"{wid} @{u.seq}：从略起止语对不上原文")
            u.text = u.text[:i] + "〔原文从略〕" + u.text[j + len(end):]
    return units


def align_lines(grc, zh_text):
    """诗行、对话等原文与译文行数相同时，逐行对齐；否则整个单元左右对照。"""
    g = [x for x in split_at(grc, "vl") if x]
    z = [l for l in zh_text.split("\n") if l.strip()]
    if len(g) > 1 and len(g) == len(z):
        return list(zip(g, z))
    return [(grc, zh_text)]


def short_label(label):
    return re.sub(r"^book\s+", "", label)


def volume_titles():
    vols = read_csv(VOLUMES)
    seen, total = {}, {}
    for v in vols:
        total[(v["period"], v["group"])] = total.get((v["period"], v["group"]), 0) + 1
    out = {}
    for v in vols:
        key = (v["period"], v["group"])
        seen[key] = seen.get(key, 0) + 1
        base = f"{PERIOD_ZH[v['period']]}时期·{GROUP_ZH.get(v['group'], v['group'])}"
        auto = base + (f"（{zh_num(seen[key])}）" if total[key] > 1 else "")
        out[v["volume"]] = v["title"] or auto
    return out


def build(vid, out_dir, allow_partial, only=None, skip_untranslated=False):
    vols = {v["volume"]: v for v in read_csv(VOLUMES)}
    man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
    v = vols[vid]
    title = volume_titles()[vid]
    names = []
    p = ROOT / "glossary" / "names.tsv"
    if p.exists():
        with open(p, encoding="utf-8") as f:
            names = list(csv.DictReader(f, delimiter="\t"))
    commit = [l.split("=", 1)[1] for l in (ROOT / "source.lock").read_text().splitlines()
              if l.startswith("commit=")][0]
    works, notes, jsonl, missing, omitted_works = [], [], [], [], []
    statuses, note_no = set(), 0
    for wid, lo, hi in parse_parts(v["parts"]):
        if only and wid not in only:
            continue
        r = man[wid]
        src = cut_greek(wid, parse_greek.load(wid).units)
        path = zh_path(r["period"], r["author_slug"], wid)
        meta, units = zh.load(path) if path.exists() else ({}, [])
        if skip_untranslated and not units:
            continue
        status = meta.get("status", "draft")
        statuses.add(status)
        verse = r["format"] == "Verse"
        rows, wnotes, done, spans = [], [], set(), []
        author_zh = meta.get("author_zh", r["author_en"])
        work_zh = meta.get("title_zh", r["work_en"])
        skips = [x for x in NOT_TRANSLATED.get(wid, []) if x[0] <= hi and x[1] >= lo]
        pending = list(skips)
        for a, b, t in units:
            if b < lo or a > hi:
                continue
            skip = next((x for x in skips if a <= x[1] and b >= x[0]), None)
            if skip:  # 整段只在原位置留一条说明
                done.update(range(a, b + 1))
                if skip in pending:
                    pending.remove(skip)
                    x, y, why = skip
                    labels = [u.label for u in src[x - 1:y]]
                    spans.append([x, y, labels, True])
                    msg = omissions.note(author_zh, work_zh, wid, x, y, labels)
                    rows.append({"margin": [], "start": True, "grc": [{"k": "t", "v": "〔原文从缺〕"}],
                                 "zh": msg, "anchor": "", "notes": []})
                    jsonl.append({"eul_wid": wid, "unit": f"{x}-{y}", "labels": [], "grc": "",
                                  "zh": msg, "status": "not-translated", "volume": vid})
                continue
            body, nts = [], []
            for line in t.split("\n"):
                if line.startswith("> "):
                    note_no += 1
                    nts.append(note_no)
                    wnotes.append({"n": note_no, "label": src[a - 1].label, "text": line[2:].strip()})
                else:
                    body.append(line)
            us = src[a - 1:b]
            done.update(range(a, b + 1))
            grc = []
            labels = margin_labels(us, verse, not rows)
            for i, u in enumerate(us):
                if i:
                    grc.append({"k": "vl"} if verse else {"k": "t", "v": " "})
                if verse and i < len(labels) and labels[i]:
                    grc.append({"k": "vn", "v": short_label(labels[i])})
                grc += (segments("\n".join(split_greek(wid, u)), True) if (wid, u.seq) in pieces.SPLIT_UNITS
                         else segments(greek_of(wid, u), verse))
            text = "\n".join(body).strip()
            generic = text == OMITTED_GENERIC  # 整条从略，原位置只排占位行
            if generic:
                grc = [{"k": "t", "v": "〔原文从略〕"}]
            omitted = omissions.is_omitted(text)
            partial = not omitted and omissions.is_partial("\n".join("> " + x["text"] for x in wnotes[len(wnotes) - len(nts):]))
            if omitted or partial:
                if spans and spans[-1][1] == a - 1 and spans[-1][3] == omitted:
                    spans[-1][1] = b
                    spans[-1][2] += [u.label for u in us]
                else:
                    spans.append([a, b, [u.label for u in us], omitted])
            unit_notes = [wnotes[len(wnotes) - len(nts) + i]["text"] for i in range(len(nts))]
            if omitted:  # 从略的单元原文与译文都不排；相邻的合成一处，只排一条学者说明
                x, y, labels, _ = spans[-1]
                msg = omissions.note(author_zh, work_zh, wid, x, y, labels)
                if x < a:
                    rows[-1]["zh"] = msg
                else:
                    rows.append({"margin": [], "start": True, "grc": [{"k": "t", "v": "〔原文从略〕"}],
                                 "zh": msg, "anchor": "", "notes": []})
            pairs = [] if omitted else align_lines(grc, text)
            for i, (g, z) in enumerate(pairs):
                rows.append({"margin": [short_label(x) for x in labels] if i == 0 and not verse else [],
                             "start": i == 0, "grc": g, "zh": z, "anchor": "",
                             "notes": unit_notes if i == len(pairs) - 1 else []})
            jsonl.append({"eul_wid": wid, "unit": f"{a}-{b}", "labels": [u.label for u in us],
                          "grc": "" if omitted or generic else "\n".join("\n".join(split_greek(wid, u)) if (wid, u.seq) in pieces.SPLIT_UNITS
                                                                   else greek_of(wid, u) for u in us), "zh": "\n".join(body).strip(),
                          "status": status, "volume": vid})
        gap = [i for i in range(lo, hi + 1) if i not in done]
        if gap:
            missing.append(f"{wid}: {len(gap)} 个单元未译（自 @{gap[0]}）")
        n = int(r["units"])
        rng = "" if (lo, hi) == (1, n) else f"@{lo}–{hi}"
        tz = meta.get("title_zh", r["work_en"])
        wk = {"eul_wid": wid, "author_zh": meta.get("author_zh", r["author_en"]),
              "title_zh": tz, "author_grc": r["author_grc"], "title_grc": r["work_grc"],
              "author_en": r["author_en"], "title_en": r["work_en"], "range": rng,
              "status_zh": STATUS_ZH.get(status, status), "verse": verse, "rows": rows,
              "omitted": [f"{omissions.span(l)}（{omissions.units_ref(x, y)}{'' if full else '，单元内部分语句'}）从略："
                          f"{omissions.REASON}" for x, y, l, full in spans]}
        works.append(wk)
        if spans:
            omitted_works.append((author_zh, work_zh, wid, spans))
        if wnotes:
            notes.append({"work": f"{wk['author_zh']}《{tz}》", "items": wnotes})
    if missing and not allow_partial:
        sys.exit("本卷尚未译完：\n" + "\n".join(missing))
    # 专名索引：中文译名在本卷译文中出现的位置（页码由排版模板计算）
    all_rows = [row for w in works for row in w["rows"]]
    entries = {}
    for e in names:
        key = re.sub(r"（.*?）", "", e["中文"])
        if len(key) < 2:
            continue
        if e["中文"] in entries:
            if e["希腊文"] not in entries[e["中文"]]["grc"]:
                entries[e["中文"]]["grc"].append(e["希腊文"])
            continue
        hits = [i for i, row in enumerate(all_rows) if key in row["zh"]]
        if hits:
            for i in hits:
                all_rows[i]["anchor"] = f"r{i}"
            entries[e["中文"]] = {"zh": e["中文"], "grc": [e["希腊文"]], "at": [f"r{i}" for i in hits]}
    index = sorted(entries.values(), key=lambda e: e["zh"].encode("gb18030"))
    for e in index:
        e["grc"] = "、".join(e["grc"][:3])
    data = {"volume": vid, "title": title, "series": SERIES, "period_zh": PERIOD_ZH[v["period"]],
            "source_commit": commit, "license": LICENSE, "works": works,
            "index": index, "human_reviewed": "human-reviewed" in statuses}
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dpath = ROOT / "build" / f".{vid}.json"
    dpath.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    pdf = out_dir / f"{vid}.pdf"
    listing = omissions.volume_lines(omitted_works)
    if listing:
        (out_dir / f"{vid}.omissions.txt").write_text(listing + "\n", encoding="utf-8")
    import typst
    typst.compile(str(ROOT / "build" / "volume.typ"), output=str(pdf), root=str(ROOT),
                  sys_inputs={"data": f".{vid}.json"})
    with open(out_dir / f"{vid}.jsonl", "w", encoding="utf-8") as f:
        for j in jsonl:
            f.write(json.dumps(j, ensure_ascii=False) + "\n")
    dpath.unlink()
    print(f"{pdf}（{pdf.stat().st_size / 1e6:.1f} MB），{len(jsonl)} 个对齐单元")
    for m in missing:
        print("缺：", m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("volume")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--allow-partial", action="store_true")
    ap.add_argument("--only", nargs="*", help="只排这些作品（试样用）")
    ap.add_argument("--skip-untranslated", action="store_true", help="跳过尚无译文的作品（试样用）")
    a = ap.parse_args()
    build(a.volume, a.out, a.allow_partial, set(a.only or []), a.skip_untranslated)


if __name__ == "__main__":
    main()
