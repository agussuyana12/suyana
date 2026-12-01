"""Align known script phrases to a voiceover using silence detection + syllable DP.
Usage: python align.py voiceover.wav phrases.json out_timings.json
phrases.json: [{"text": "...", "para": int}, ...]  (para = paragraph index)
"""
import json, re, subprocess, sys

def speech_intervals(path, noise="-38dB", d=0.22):
    out = subprocess.run(["ffmpeg", "-i", path, "-af", f"silencedetect=noise={noise}:d={d}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    sil = list(zip(starts, ends + [dur] * (len(starts) - len(ends))))
    iv, cur = [], 0.0
    for s, e in sil:
        if s - cur > 0.12: iv.append([cur, s])
        elif iv: iv[-1][1] = s
        cur = e
    if dur - cur > 0.12: iv.append([cur, dur])
    return iv, dur

def syl(t):
    return max(1, len(re.findall(r"[aiueoAIUEO]+", t)))

def align(iv, phrases):
    # gaps between intervals: index g means boundary after interval g
    n, m = len(phrases), len(iv)
    w = [syl(p["text"]) for p in phrases]
    rate = sum(e - s for s, e in iv) / sum(w)
    INF = float("inf")
    # dp[i][j] = best cost covering phrases[:i] with intervals[:j]
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    bk = [[0] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for i in range(1, n + 1):
        for j in range(i, m + 1):
            for k in range(i - 1, j):
                if dp[i - 1][k] == INF: continue
                spoken = sum(iv[x][1] - iv[x][0] for x in range(k, j))
                exp = w[i - 1] * rate
                c = ((spoken - exp) / max(exp, 0.4)) ** 2
                if i < n:  # boundary after interval j-1: reward long pauses at paragraph breaks
                    gap = iv[j][0] - iv[j - 1][1] if j < m else 0
                    newpara = phrases[i]["para"] != phrases[i - 1]["para"]
                    c += (0.6 - min(gap, 1.0)) * (1.5 if newpara else 0.3)
                if dp[i - 1][k] + c < dp[i][j]:
                    dp[i][j], bk[i][j] = dp[i - 1][k] + c, k
    res, j = [], m
    for i in range(n, 0, -1):
        k = bk[i][j]; res.append((iv[k][0], iv[j - 1][1])); j = k
    return res[::-1]

if __name__ == "__main__":
    wav, pj, oj = sys.argv[1:4]
    phrases = json.load(open(pj))
    iv, dur = speech_intervals(wav)
    t = align(iv, phrases)
    for p, (s, e) in zip(phrases, t): p["start"], p["end"] = round(s, 3), round(e, 3)
    json.dump({"duration": dur, "phrases": phrases}, open(oj, "w"), ensure_ascii=False, indent=1)
    for p in phrases: print(f'{p["start"]:6.2f}-{p["end"]:6.2f}  {p["text"]}')
