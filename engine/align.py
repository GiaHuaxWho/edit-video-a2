import sys, json, re, difflib
from faster_whisper import WhisperModel

audio, script_txt, out = sys.argv[1:4]
norm = lambda w: re.sub(r"[^\w]", "", w.lower())
script = [w for w in open(script_txt, encoding="utf8").read().split() if norm(w)]
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = model.transcribe(audio, language="vi", word_timestamps=True, vad_filter=False)
hyp = [(norm(w.word), w.start, w.end) for s in segs for w in s.words if norm(w.word)]
sm = difflib.SequenceMatcher(None, [norm(w) for w in script], [h[0] for h in hyp], autojunk=False)
res = [None] * len(script)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        for k in range(i2 - i1):
            res[i1 + k] = [hyp[j1 + k][1], hyp[j1 + k][2]]
    elif tag == "replace" and (i2 - i1) == (j2 - j1):
        for k in range(i2 - i1):
            res[i1 + k] = [hyp[j1 + k][1], hyp[j1 + k][2]]
total = hyp[-1][2]
# nội suy các chữ chưa khớp
i = 0
while i < len(res):
    if res[i] is None:
        j = i
        while j < len(res) and res[j] is None:
            j += 1
        t0 = res[i - 1][1] if i > 0 else 0.0
        t1 = res[j][0] if j < len(res) else total
        n = j - i
        for k in range(n):
            res[i + k] = [t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n]
        i = j
    else:
        i += 1
matched = sum(1 for t in sm.get_opcodes() if t[0] == "equal" for _ in range(t[2] - t[1]))
json.dump([{"word": w, "start": r[0], "end": r[1]} for w, r in zip(script, res)], open(out, "w", encoding="utf8"), ensure_ascii=False)
print(f"{out}: {len(script)} chữ script, khớp {matched}, voice~{total:.2f}s")
