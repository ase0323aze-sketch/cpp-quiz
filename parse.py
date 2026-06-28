# -*- coding: utf-8 -*-
"""CPP-B級 問題集PDF -> questions.js / questions.json パーサ"""
import re, json, io
from pypdf import PdfReader

SRC = r"C:\Users\PC_User\Downloads\CPP-B級_完全対策問題集.pdf"
OUT_DIR = r"C:\Users\PC_User\Claude\cpp-quiz"

reader = PdfReader(SRC)
lines = []
for page in reader.pages:
    txt = page.extract_text() or ""
    for ln in txt.split("\n"):
        lines.append(ln.rstrip())

# 解答・解説編の開始位置（2回目の "解答・解説編"）
ans_starts = [i for i, l in enumerate(lines) if l.strip() == "解答・解説編"]
ans_start = ans_starts[-1]

chap_re = re.compile(r"^第(\d+)章\s*(.+)$")
q_head_re = re.compile(r"^問(\d+)$")
choice_re = re.compile(r"^[　\s]*([アイウエ])[．.](.*)$")
ans_re = re.compile(r"^問(\d+)　?正解[：:]\s*([アイウエ])")
skip_re = re.compile(r"^(====|（\d+問）|目\s*次|2026|CPP|全\d|✓|※|購買|調達マネジメント/|専門領域)")

# ---- 章タイトル収集 ----
chapters = {}
for l in lines[:ans_start]:
    m = chap_re.match(l.strip())
    if m:
        chapters[int(m.group(1))] = m.group(2).strip()

# ---- 問題本文パート ----
questions = {}
cur_chap = None
i = 0
while i < ans_start:
    l = lines[i].strip()
    cm = chap_re.match(l)
    if cm:
        cur_chap = int(cm.group(1))
        i += 1
        continue
    qm = q_head_re.match(l)
    if qm:
        qid = int(qm.group(1))
        i += 1
        qtext_lines = []
        choices = {}
        cur_choice = None
        while i < ans_start:
            cur = lines[i]
            s = cur.strip()
            if q_head_re.match(s) or chap_re.match(s):
                break
            cmt = choice_re.match(cur)
            if cmt:
                cur_choice = cmt.group(1)
                choices[cur_choice] = cmt.group(2).strip()
            elif cur_choice:
                if s and not skip_re.match(s):
                    choices[cur_choice] += s
            else:
                if s and not skip_re.match(s):
                    qtext_lines.append(s)
            i += 1
        questions[qid] = {
            "id": qid,
            "chapter": cur_chap,
            "chapterTitle": chapters.get(cur_chap, ""),
            "question": "".join(qtext_lines),
            "choices": choices,
        }
        continue
    i += 1

# ---- 解答・解説パート ----
i = ans_start + 1
while i < len(lines):
    s = lines[i].strip()
    am = ans_re.match(s)
    if am:
        qid = int(am.group(1))
        ans = am.group(2)
        i += 1
        exp_lines = []
        while i < len(lines):
            t = lines[i].strip()
            if ans_re.match(t) or chap_re.match(t) or t == "解答・解説編":
                break
            if t and not skip_re.match(t) and not t.startswith("マークシート"):
                exp_lines.append(t)
            i += 1
        if qid in questions:
            questions[qid]["answer"] = ans
            questions[qid]["explanation"] = "".join(exp_lines)
        continue
    i += 1

data = [questions[k] for k in sorted(questions)]

# 検証
missing_ans = [q["id"] for q in data if "answer" not in q]
bad_choices = [q["id"] for q in data if len(q.get("choices", {})) != 4]
print("total questions:", len(data))
print("missing answer:", missing_ans[:20], "count", len(missing_ans))
print("not-4-choices:", bad_choices[:20], "count", len(bad_choices))

with io.open(OUT_DIR + r"\questions.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
with io.open(OUT_DIR + r"\questions.js", "w", encoding="utf-8") as f:
    f.write("window.QUESTIONS = ")
    json.dump(data, f, ensure_ascii=False)
    f.write(";")
print("written.")
