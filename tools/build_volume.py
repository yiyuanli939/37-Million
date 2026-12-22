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

# 单元内部分语句从略：{(eul_wid, 单元号): (起始串, 结束串)}；原文与对齐数据里同时切掉
GREEK_CUTS = {
    ("okg-ew", 7): [("ἔσθ’ ἥβης ἐρατοῖσιν", "καὶ γλυκεροῦ στόματοσ‘")] * 2,
    ("okg-fh", 159): [("ἐδόκει γὰρ αὐτὸς", "μεῖξιν")],
    ("okg-fn", 10): [("παιδός τ’ ἠδὲ γυναικός", "γίνεται ἁρμόδια")],
    ("rhq-ap", 2934): [("παιδικά ποτε", "ἑαυτοῦ γενόμενον")],
    ("rhq-ap", 4174): [("παιδικὰ δέ ποτε", "Ἀπικίου γενόμενος,")],
    ("rhq-ap", 4260): [("προδιαφθαρείσης", "διολέσθαι")],
    ("rhq-ap", 4487): [("τά γε οἰκήματα", "ὕβριζεν,")],
    ("rhq-ap", 4729): [("καὶ ἀσελγαίνων", "ἐς τὰ μειράκια")],
    ("rhq-ap", 4736): [("καὶ μειρακίοις", "ποιεῖν ἐδίδαξε")],
    ("rhq-ap", 4737): [("ὃ γάρ τοι", "ψεῦδος ὄν")],
    ("rhq-ap", 4789): [("μετὰ μειρακίων", "καθεύδοντας")],
    ("rhq-ap", 4865): [("ἔπειτα καὶ παῖδα", "ἑώρτασαν")],
    ("rhq-ap", 2161): [("ὅπως μὲν τὴν ὥραν", "ἀφ’ οὗπερ ἠδυνήθη")],
    ("rhq-al", 136): [("παιδικὰ δέ ποτε", "Ἀπικίου γενόμενος")],
    ("rhq-al", 151): [("τῆς κόρης, ἣν", "τῷ δεσμωτηρίῳ διολέσθαι")],
    ("rhq-al", 171): [("τούς τε παῖδας", "τῶν σεμνοτάτων")],
    ("rhq-al", 190): [("ἀσελγαίνων", "ἐς τὰ μειράκια")],
    ("rhq-al", 191): [("καὶ μειρακίοις ἐξώροις", "ποιεῖν ἐδίδαξε")],
    ("rhq-al", 201): [("μετὰ μειρακίων", "καθεύδοντας")],
    ("rhq-al", 205): [("ἔς τε τὰ πορνεῖα", "καὶ κόραι καὶ γυναῖκες.")],
    ("rhq-al", 206): [("καὶ ἦν ἐξουσία", "συνεγίνοντο.")],
    ("rhq-al", 211): [("καὶ οὕτω γε αὐτὴν", "αὐτοὶ οἱ Ῥωμαῖοι ἑώρτασαν.")],
    ("rhq-al", 217): [("ὠνόμασε δὲ Σαβῖναν", "ὥσπερ τι ἐσθίων.")],
    ("rhq-al", 221): [("ὁ Σπόρον", "γεγαμηκώς")],
    ("rhq-al", 227): [("ἐπεὶ ὅτι γε παιδικὰ", "αὐτὸν ἐνόμισαν.")],
    ("rhq-al", 230): [("τό τε τῷ Σπόρῳ", "συνεῖναι")],
    ("rhq-al", 234): [("ὃν ᾔδεσαν", "πεπορνευκότα")],
    ("rhq-al", 256): [("Ἐαρίνου", "εὐνούχου ἐρῶν")],
    ("rhq-al", 258): [("καὶ πρὸς μειράκια", "καὶ πρὸς μειράκια")],
    ("rhq-al", 269): [("περὶ μειράκια", "καὶ "), ("ἔν τε τοῖς παιδικοῖς", "οὐδένα ἐλύπησεν")],
    ("rhq-al", 287): [("παιδικά τε", "αὐτοῦ ἐγεγόνει"), ("ἤτοι διὰ", "τὸν ἔρωτα αὐτοῦ ἢ")],
    ("rhq-al", 310): [("ἐχρῆτο δὲ καὶ", "τῆς κόρης μητρί")],
    ("rhq-al", 316): [("παιδικά", "παιδικά")],
    ("rhq-al", 326): [("καὶ τῶν παιδικῶν", "καὶ τῶν παιδικῶν")],
    ("rhq-al", 354): [("καὶ τοῖς μειρακίοις", "διαβολῆς χρώμενος")],
    ("rhq-al", 359): [("καὶ παῖδας", "ὕβριζον")],
    ("rhq-al", 389): [("καὶ γὰρ ἠνδρίζετο", "ἑκάτερα ἀσελγέστατα."), ("ἵνα δὴ θᾶσσον", "ἀνὴρ εἶναι δυνάμενος"), ("ἀσεβέστατα", "ᾔσχυνε")],
    ("rhq-al", 391): [("γυναιξὶ μὲν γὰρ", "ἀποδεῖξαι ἠθέλησεν.")],
    ("rhq-al", 393): [("καὶ ὁ μὲν συλλουσάμεν", "ὃ καὶ ἔσωσεν αὐτόν.")],
    ("oba-aa", 1): [("καὶ ὅτι μὲν οἱ ταύτης", "οὐδὲ γαμήσεται;")],
    ("oba-ab", 2): [("καὶ ὅτι μὲν οἱ", "γαμοῦνται παρθένοι.")],
    ("oba-ab", 3): [("ὅτι δὲ ἡ φύσις", "οὐδὲ γαμήσεται;")],
    ("oec-ac", 33): [("Ἀντιλέων ἠράσθη", "μηδενὸς αὐτὸν ἁμαρτήσεσθαι.")],
    ("oec-ac", 34): [("καὶ ἐπειδὴ ἀφίκετο", "αὐτὸν βίᾳ ἄγεσθαι,")],
    ("oec-ac", 62): [("ταύτης εἰς ἔρωτα", "αὐτῇ συνῆλθεν.")],
    ("oec-ac", 63): [("ἀναφανδὸν", "αὐτῇ ἐμίσγετο.")],
    ("oec-ac", 68): [("ᾧ ἔπι νύμφη", "ἀεικὲς ἔπος.")],
    ("oec-ac", 72): [("ἔνθα δὴ ὡς ἀφικόμεναι", "περιέρρηξαν αὐτόν.")],
    ("oec-ac", 74): [("πολλὴν ἐπιθυμίαν", "ὄντι Ἀκάμαντι·")],
    ("oec-ac", 76): [("συγκατακλίνει", "ἐξέπλησε τὴν ἐπιθυμίαν,")],
    ("oec-ac", 78): [("ἡ μήτηρ αὐτοῦ", "περαιτέρω καταξαινομένην.")],
    ("oec-ac", 81): [("καὶ ἐπειδὴ εἰς πολὺν", "ἐπ〈αγ〉άγοιτο αὐτόν,")],
    ("oec-ac", 82): [("καὶ μελλούσης κατακλίνεσθαι", "καὶ μελλούσης κατακλίνεσθαι")],
    ("oec-ac", 90): [("βιαζόμενον", "βιαζόμενον")],
    ("oec-ac", 98): [("εἰς ἐπιθυμίαν ἀφίκετο", "πάνυ καλοῦ παιδός"), ("τοῦτον ἐξαλλάγμασι", "σὺν αὐτῷ μένειν."), ("καὶ πόθου τοῦ παιδὸς", "καὶ πόθου τοῦ παιδὸς")],
    ("oec-ac", 121): [("ταύτην ὑπελθὼν", "ἐξεπίμπλασαν τὴν ἐπιθυμίαν.")],
    ("pdc-ar", 182): [("ἄμφω δὲ", "γενομένω παιδικά")],
    ("qgs-aa", 13): [("οὗ Θάμυρις", "ἐρᾶν ἀρρένων.")],
    ("qgs-aa", 14): [("ἐρώμενον ὄντα", "ἐρώμενον ὄντα")],
    ("qgs-aa", 101): [("Ἡρακλέους δὲ ἐρώμενος", "Ἡρακλέους δὲ ἐρώμενος")],
    ("qgs-aa", 223): [("Ἡρακλέους ἐρώμενος", "Ἡρακλέους ἐρώμενος")],
    ("qgs-aa", 307): [("ἴσχουσι γὰρ ἔρωτα παιδὸς", "ἴσχουσι γὰρ ἔρωτα παιδὸς"), ("τοῦ δὲ παιδὸς πρὸς", "οἰκείως ἔχοντος")],
    ("qgs-aa", 308): [("ἔνιοι δὲ αὐτοὺς", "διὰ τοῦτον στασιάσαι.")],
    ("qgs-aa", 346): [("καὶ τούτου παῖδα", "ἐρασθεὶς ἀναρπάζει.")],
    ("qgs-aa", 415): [("τοῦτον εἶναι", "ἐρώμενον λέγουσιν,")],
    ("qgs-aa", 467): [("καὶ Ἀχιλλέως ἐρώμενος γίνεται", "καὶ Ἀχιλλέως ἐρώμενος γίνεται")],
    ("qiq-aa", 13): [("(οὐ γὰρ ἔτι", "ἐπονομάζεσθαι)")],
    ("rhq-ab", 6): [("εἰς τὴν ὥραν", "ἀσελγῶς ὕβρισεν")],
    ("rhq-ab", 7): [("καὶ ἀσελγαίνων", "ἐς τὰ μειράκια"), ("καὶ ταῖς παρθένοις", "φίλων χρώμενος"), ("τοῦ ἐρωμένου", "τοῦ ἐρωμένου")],
    ("rhq-ag", 80): [("Ἄβιτος, ὥς φησι", "τέχνῃ ποιεῖσθαι.")],
    ("rhq-aj", 3): [("εἰς τὴν ὥραν", "ἀσελγῶς ὕβρισεν")],
    ("rnk-aa", 12): [("καὶ μέρη τοῦ σώματος", "ἵνα Ἁβροκόμης ἴδῃ")],
    ("rnk-aa", 35): [("ἀπολαύσαντες ἀλλήλων", "χρόνῳ καλῶν")],
    ("rnk-aa", 115): [("Ἑορτῆς ἀγομένης", "κατελεῆσάν με")],
    ("rnk-aa", 116): [("Καὶ τὰ πρῶτά γε", "ἀνύποπτον ἦν")],
    ("rnk-aa", 118): [("φίλημα σπάνιον", "ἐγίνετο καὶ")],
    ("rnk-aa", 119): [("καὶ εὑρίσκω συγκατακείμενον", "τῷ παιδὶ")],
    ("rnk-aa", 177): [("ὁ μὲν γὰρ περιληψόμενος", "πρὸς αὐτήν")],
    ("rnk-aa", 185): [("καὶ ἀπηλαύσαμεν", "ἕνεκα συνήλθομεν")],
    ("rnk-aa", 206): [("Ἴσως μὲν γὰρ", "μεθύουσι πολλοῖς")],
    ("rnk-aa", 245): [("Ἱππόθοος δὲ καὶ τὸ μειράκιον", "ὁ Κλεισθένης ὁ καλός")],
    ("rnk-aa", 246): [("καὶ κατεφίλει", "συνεχῶς")],
    ("rte-aa", 28): [("Ἔπεισε δὲ αὐτὸν", "ἦν ἔρωτος ἀρχή.")],
    ("rte-aa", 41): [("Χείλη μὲν ῥόδων", "κηρίων γλυκύτερον.")],
    ("rte-aa", 58): [("Φωράσας τοῦτο", "τοιοῦτον, οὐδὲ αἱ λόχμαι.")],
    ("rte-aa", 59): [("Ἀλλὰ φιλῆσαι δέδοικα", "ἀφυπνίσω.")],
    ("rte-aa", 62): [("καὶ προφάσεως λαβόμενος", "τὰς χεῖρας")],
    ("rte-aa", 76): [("λούει τὸν Δάφνιν", "εἰσαγαγοῦσα].")],
    ("rte-aa", 77): [("Καὶ αὐτὴ τότε πρῶτον", "δεόμενον·")],
    ("rte-aa", 79): [("Οὐ μὴν ὁ Δάφνις", "κάλλος ἐκκεκαλυμμένον.")],
    ("rte-aa", 101): [("ὅτι μὴ φίλημα", "γυμνοῖς σώμασι.")],
    ("rte-aa", 106): [("Ὅσα εἶπεν ἄρα", "δεύτεροι μετὰ Φιλητᾶν.")],
    ("rte-aa", 112): [("Ἴσως δὲ ἄν τι", "ἔπραξαν,")],
    ("rte-aa", 126): [("τό τε μάλιστα", "ἁπαλοῖς τοῖς χείλεσι.")],
    ("rte-aa", 171): [("εἶτα ἀλλήλους ἐφίλουν", "πλέον ἀνίσταντο."), ("Καὶ τούτοις ἅπασι", "θρασύτεροι,")],
    ("rte-aa", 206): [("Πολὺ δὲ μᾶλλον", "ἔρωτος ἔργα.")],
    ("rte-aa", 207): [("Αὕτη ἡ Λυκαίνιον", "δώροις δελεάσασα.")],
    ("rte-aa", 209): [("Συναλγήσασα δὴ", "τι τοιόνδε.")],
    ("rte-aa", 212): [("καὶ ἐκέλευσάν σε", "ἔρωτος ἔργα.")],
    ("rte-aa", 219): [("Γνοὺς δὲ τὰ συνήθη", "μετ’ αὐτῆς,"), ("οἷον ἐν τῇ τέρψει", "ὡς ἀκίνδυνον·")],
    ("rte-aa", 229): [("ἤδη ποτὲ καὶ γυμνοὶ", "ἐτάραξε τὸ αἷμα.")],
    ("rte-aa", 230): [("Ἀμέλει καὶ δεδοικὼς", "ᾐδεῖτο πυθέσθαι.")],
    ("rte-aa", 231): [("ἣ τάχα μικρὸν", "μήλοις ἢ ῥόδοις,")],
    ("rte-aa", 235): [("καὶ βούλεται συγκαθεύδειν", "πιθήκῳ πλουσίῳ")],
    ("rte-aa", 244): [("ἤδη δὲ καὶ ἡλικίαν", "μετ’ ἀλλήλων.")],
    ("rte-aa", 282): [("μετὰ δὲ τοῦτο", "καὶ μακρόν.")],
    ("rte-aa", 288): [("Ὁ δὲ Γνάθων προσεκκαυθεὶς", "κατεφίλει.")],
    ("rte-aa", 300): [("παροίνημα δὲ Γνάθωνος", "σπουδάζει.")],
    ("rte-aa", 319): [("νυκτὸς δὲ γενομένης", "κοιμήσεται.")],
    ("rte-aa", 325): [("τὸν δὲ Δάφνιν ὁ Διονυσοφάνης", "κατέκλινεν αὐτούς.")],
    ("rte-aa", 342): [("Δάφνις δὲ καὶ Χλόη", "παίγνια.")],
    ("pdc-ah", 396): [("παιδικῶν", "γενομένου")],
    ("pdc-ah", 516): [("λεγόμενος δ’ ἐς ταύτην", "νέος ἱππαρχῶν εἵπετο.")],
    ("pqy-ad", 29): [("ἡ παιδίσκη εἶπεν “ποῦ ἐστιν", "ἀλλ’ ἔμπροσθεν.”")],
    ("pqy-ad", 125): [("αὕτη πᾶσι", "καὶ ὃν πρῶτον εἶχες νοῦν.‘")],
    ("pqy-ae", 28): [("σὺ δέ, κυρία, ἐβούλου", "αἰσχῦναι τὸν φιλόσοφον.")],
    ("pqy-ae", 135): [("ἀνήρ τις ἐρασθεὶς", "ἐβιάσατο.")],
    ("pqy-ae", 136): [("ἡ δὲ ἔλεγε", "ἢ σοί.‘")],
    ("rey-aa", 60): [("πληγεὶς", "ἔρωτι")],
    ("rey-aa", 74): [("ᾔσχυνεν ἐν τῇ λόχμῃ", "ᾔσχυνεν ἐν τῇ λόχμῃ")],
    ("rey-aa", 78): [("κατ’ ἀνάγκας", "τὴν παρθενίαν")],
    ("rey-aa", 81): [("ἐγένοντο δ’ αὐτοῦ καὶ ἐρασταὶ", "συνέμενεν.")],
    ("rey-aa", 90): [("καὶ ἐμίγνυτο πρὸ γάμου", "κατὰ βίαν.")],
    ("rey-aa", 124): [("ἔρωτα ἐνέβαλεν ἄρκτου", "ἐμίγνυτο τῷ ἄρκτῳ.")],
    ("rey-aa", 136): [("ἔρως ἔλαβε", "τοῦ παιδὸς")],
    ("rey-aa", 150): [("ἠράσθησαν", "ἠράσθησαν")],
    ("rey-aa", 166): [("καὶ ὁ Μίνως κατὰ πόθον", "βιάζεσθαι")],
    ("rey-aa", 187): [("δεινὸς γὰρ αὐτὴν ἔρως", "ἐπὶ τῷ πατρί."),
                      ("ἐπεὶ δὲ τὸ πάθος", "εἰς τὴν κοίτην.")],
    ("rey-aa", 188): [("ὁ δὲ Θείας", "ἄθεσμον ἔργον.")],
    ("rey-aa", 211): [("ἐπειράθη τῆς παιδός", "τῶν γονέων.")],
    ("npw-aa", 30): [("μόλις οὖν ἐκεῖνος", "τῆς ἐπιθυμίας.")],
    ("npw-aa", 121): [("εἰσελθοῦσαν δὲ", "τραῦμα ποιήσῃ.")],
    ("npw-aa", 172): [("ἐρωτικὴν γὰρ", "οὐκ ἀργήν.")],
    ("npw-aa", 344): [("μνήσθητι τοῦ θαλάμου", "πεῖραν ἐλάβομεν.")],
    ("npw-aa", 413): [("πάντες δ’ ἠρήσαντο", "κλιθῆναι·")],
    ("npw-aa", 495): [("κνήμας ἀνεζωσμένην", "ἀσταθμήτου πλῆρες.")],
    ("qek-aa", 1): [("και τοτε πρωτον", "λαβει(ν)·"),
                    ("επ [ε]με ετραπ", "ελαβε[ν]"),
                    ("καταφιλη", "καταφιλη")],
    ("qek-ab", 2): [("καὶ τότε πρῶτον", "λαβεῖν."),
                    ("ἐπ’ [ἐ]μὲ", "ἔλαβε[ν]")],
}


def apply_cuts(wid, units):
    for u in units:
        for start, end in GREEK_CUTS.get((wid, u.seq), []):
            i = u.text.index(start)
            j = u.text.index(end, i) + len(end)
            u.text = u.text[:i] + "〔原文从略〕" + u.text[j:]
    return units


# 单元里只删去个别语句：{(eul_wid, 单元): (起句, 止句)}；止句为 None 表示删到单元末尾
SENTENCE_CUTS = {
    ("qsg-bj", 52): ("τὴν ἑαυτοῦ ἐνεκίσσησεν", "τὴν Εὔαν. "),
    ("qsg-bj", 53): ("αὐτὸς τὴν γυναῖκα", "ἐπιθυμίαν στήσητε; "),
    ("qsg-bj", 54): [("οὐ συγγινόμενος αὐτῇ, ", "οὐ συγγινόμενος αὐτῇ, "), ("μὴ βουλομένη", None)],
    ("qsg-bj", 62): ("ἵνα κἂν", None),
    ("qsg-bj", 68): [("〈οὕτως", "ἀσχημοσύνην ὑμῶν"), ("ὁμιλοῦντας ἀλλήλοις", "ὁμιλοῦντας ἀλλήλοις")],
    ("qsg-bj", 69): [("ὄρεξιν", "ὄρεξιν"), ("〈συ〉γγινομένους αὐτούς", "〈συ〉γγινομένους αὐτούς")],
    ("qsg-bj", 70): ("〈εἶ〉χ〈ο〉ν ὁμιλίας", "συνουσίας. "),
    ("qsg-bj", 74): ("καὶ τὴν δεινὴν αὐτῶν ἐπιθυμίαν", "θυγατέρας Ἰσραὴλ, "),
    ("qsg-bj", 483): ("παρθένων τε καὶ γυναικῶν", "ἐμπαιζομένων, "),
    ("qsg-bj", 493): ("οἱ ἐκ τῶν δύο", "γεγεννημένοι· "),
    ("pci-aa", 21): ("καὶ παιδοφθορῶν", "καὶ παιδοφθορῶν"),
    ("pci-aa", 22): ("διὰ τὸν ἐρώμενον", "Ἄττιν"),
    ("pci-aa", 23): [("ταύτην μοι", "ὀρφανήν"), ("Ζεὺς καὶ θυγατρὶ", "κυεῖ")],
    ("pci-aa", 24): [("Ἀϊδωνεὺς ἁρπάζει", "τὴν Κόρην"), ("τὴν ἀκρασίαν", "νικήσασα"), ("τὸν ἐρώμενον", "τὸν ἐρώμενον")],
    ("pci-aa", 27): [("δράκων δὲ", "Φερσέφασσαν"), ("καὶ δι’ οἰνοχοΐαν", "σεμνύνεται")],
    ("pci-aa", 28): [("καλὸς ὁ κύκνος", "μοιχὸς ἦν"), ("τῶν Λευκιππίδων", "ἁρπασταί")],
    ("pci-aa", 56): ("παιδεραστίᾳ", "ὑπερήνεγκεν"),
    ("pci-aa", 57): ("κόρην ἁρπάσαι", "θέλεις"),
    ("pci-aa", 63): ("καὶ ὁ τὰς πεντήκοντα", "διακορεύσας"),
    ("pci-aa", 73): ("κἂν Ποσειδῶνος", "ἐρώμενος"),
    ("pci-aa", 79): ("νομίζουσιν γοῦν", "πειρωμένων"),
    ("pci-aa", 92): [("συλλαμβάνουσαν", "φθορέως"), ("τὴν Εὐρώπην", "καθιδρύσαντος")],
    ("pci-aa", 93): [("ὅτι τὴν Ἀγήνορος", "ἀπηνέγκατο"), ("ἧς τὴν ἀσέλγειαν", "προῄρησθε")],
    ("pci-aa", 96): [("διὰ τί τὴν Ἡφαιστίωνος", "ἐντέχνως ποιεῖ"), ("τὸν ἀνδρόγυνον", "τὸν ἀνδρόγυνον")],
    ("pci-aa", 101): ("Εὐρώπης ἁρπαγὴ", "Εὐρώπης ἁρπαγὴ"),
    ("pci-aa", 104): [("ἥ τε ἐκ Φοινίκης", "ἀνακομιδή"), ("τῆς Κόρης ἡ ἁρπαγὴ", "τῆς Κόρης ἡ ἁρπαγὴ")],
    ("qsg-at", 135): ("δι’ ὑπερβολὴν", "Διός, "),
    ("qsg-at", 136): ("Οὐρανῷ εὐνηθεῖσα", "Οὐρανῷ εὐνηθεῖσα"),
    ("qsg-at", 210): ("παιδερασταί, ", "παιδερασταί, "),
    ("qsg-at", 215): ("παιδερασταί, ", "παιδερασταί, "),
    ("qsg-at", 218): ("παιδερασταί, ", "παιδερασταί, "),
    ("qsg-at", 219): ("παιδερασταί, ", "παιδερασταί, "),
    ("qsg-at", 497): ("εἰς ἣν ὁ ὄφις εἰσερχόμενος", "τῷ ὁμοιώματι, "),
    ("qsg-at", 503): [("ἐντεταμένην", "αἰσχύνην, "), ("ἀποφεύγουσαν", "διώκων ")],
    ("qsg-at", 525): ("μὴ δείξειν", None),
    ("qsg-at", 526): ("σπουδῇ δὲ", "μετὰ τὴν γνῶσιν "),
    ("qsg-at", 545): ("προσῆλθε γὰρ τῇ Εὔᾳ", None),
    ("qsg-at", 556): (None, None),
    ("qsg-at", 557): (None, "ἡ Ἐδέμ. "),
    ("qsg-at", 621): [("ἐπὶ τέγους ", "τέγους "), ("στῆναι", "στῆναι")],
    ("qsg-at", 622): ("ἐρασθεὶς", "εἶχε, "),
    ("qsg-at", 1032): ("ἢ ἀδελφῇ", "ἢ θυγατρί, "),
    ("qsg-at", 1135): ("ἀπρογνώστως ἐλθεῖν", "αὐτῇ〉 "),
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
    ("qya-ah", 3317): ("οὐδ’ ἂν προκαλῆται", None),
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
        src = cut_greek(wid, apply_cuts(wid, parse_greek.load(wid).units))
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
