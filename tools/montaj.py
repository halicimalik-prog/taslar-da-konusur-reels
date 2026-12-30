#!/usr/bin/env python3
"""Taşlar da Konuşur montajı: python3 montaj.py <ep_dir>
ep_dir/spec.json: {"title": "...", "sentences": [[scene_no, "cümle"], ...], "end": "..."}
ep_dir: c1.mp4..cN.mp4, voice.mp3, music.mp3 -> final.mp4
Higgsfield sandbox'ında çalışır (ffmpeg, faster-whisper, DejaVu Serif hazır).
Müzik: https://d8j0ntlcm91z4.cloudfront.net/user_3MKPOmF7ngIMr8HhG8X5MT58qef/hf_20261210_195839_2a94c149-b430-4cae-aa8a-8a5814c608ad.mp3"""
import json, re, subprocess, sys, os
from faster_whisper import WhisperModel
D = sys.argv[1]; os.chdir(D)
spec = json.load(open('spec.json', encoding='utf-8'))
def run(c): subprocess.run(c, check=True)
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
norm = lambda w: re.sub(r'[^\wçğıöşüâîû]', '', w.lower().replace('I','ı').replace('İ','i'))
m = WhisperModel('small', compute_type='int8')
segs, _ = m.transcribe('voice.mp3', language='tr', word_timestamps=True)
words = []
for s in segs:
    for w in s.words:
        if words and w.word.strip()[:1] in ("'", "’") :
            words[-1] = type(w)(start=words[-1].start, end=w.end, word=words[-1].word + w.word.strip(), probability=w.probability)
        else:
            words.append(w)
V = dur('voice.mp3')
# her cümlenin başlangıç/bitişini bulanık eşlemeyle bul (Whisper kelimeyi bölse/birleştirse de kaymaz)
import difflib
sw = []  # (cümle no, kelime)
for k, (sc, text) in enumerate(spec['sentences']):
    sw += [(k, norm(w)) for w in text.split() if norm(w)]
ww = [norm(w.word) for w in words]
sm = difflib.SequenceMatcher(None, [x[1] for x in sw], ww, autojunk=False)
eslesen = {}
for blk in sm.get_matching_blocks():
    for j in range(blk.size):
        eslesen[blk.a + j] = blk.b + j
times = []
for k, (sc, text) in enumerate(spec['sentences']):
    idx = [i for i, x in enumerate(sw) if x[0] == k]
    m = [eslesen[i] for i in idx if i in eslesen]
    if m:
        a, b = words[min(m)].start, words[max(m)].end
    else:
        a = times[-1][3] if times else 0.0; b = a + 1.0
    times.append((sc, text, a, b))
print('kelime:', len(words), 'eşlenen:', len(eslesen), '/', len(sw))
# SES KONTROLÜ: senaryoyla birebir uyuşmayan her kelimeyi göster
hatalar = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != 'equal':
        hatalar.append(f"senaryo: {' '.join(x[1] for x in sw[i1:i2]) or '-'}  |  ses: {' '.join(ww[j1:j2]) or '-'}")
if hatalar:
    print('UYARI - sesle senaryo uyuşmuyor (kulakla kontrol et, Whisper yanılmış olabilir):')
    for h in hatalar: print('   ', h)
# sahne sınırları
scenes = sorted({t[0] for t in times})
start = {s: min(t[2] for t in times if t[0]==s) for s in scenes}
bounds = []
for k, s in enumerate(scenes):
    a = 0.0 if k == 0 else start[s] - 0.15
    b = (start[scenes[k+1]] - 0.15) if k+1 < len(scenes) else V + 2.8
    bounds.append((s, a, b))
parts = []
for s, a, b in bounds:
    d = b - a; c = f'c{s}.mp4'; cd = dur(c)
    f = max(d / cd, 1.0)
    run(['ffmpeg','-y','-loglevel','error','-i',c,'-vf',
         f"setpts={f:.4f}*PTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p",
         '-t',f'{d:.3f}','-an','-c:v','libx264','-preset','veryfast','-crf','19',f'p{s}.mp4'])
    parts.append(f'p{s}.mp4'); print(f'sahne {s}: {a:.2f}-{b:.2f} ({d:.2f} sn, yavaşlatma x{f:.2f})')
# ÖN GÖSTERİM (spec "on": {"sahne": n, "metin": "..."}): o sözün görüntüsü+sesi başa eklenir, karartmasız kesme
off = 0.0; SES = 'voice.mp3'; on = spec.get('on')
if on:
    hedef = [norm(w) for w in on['metin'].split() if norm(w)]
    kel = [x[1] for x in sw]
    i0 = next(i for i in range(len(kel)) if kel[i:i+len(hedef)] == hedef and spec['sentences'][sw[i][0]][0] == on['sahne'])
    bul = [eslesen[i] for i in range(i0, i0+len(hedef)) if i in eslesen]
    oa = max(words[min(bul)].start - 0.06, 0); ob = words[max(bul)].end + 0.12
    if 'bas' in on: oa = on['bas']
    if 'son' in on: ob = on['son']
    off = round((ob - oa) * 30) / 30; ob = oa + off
    sb = next(a for s, a, b in bounds if s == on['sahne'])
    run(['ffmpeg','-y','-loglevel','error','-ss',f'{oa-sb:.3f}','-i',f"p{on['sahne']}.mp4",'-t',f'{off:.3f}','-an','-c:v','libx264','-preset','veryfast','-crf','19','-r','30','-pix_fmt','yuv420p','p0.mp4'])
    run(['ffmpeg','-y','-loglevel','error','-i','voice.mp3','-filter_complex',
         f'[0:a]asplit[x][y];[x]atrim={oa:.3f}:{ob:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={off-0.08:.3f}:d=0.08[a];[y]asetpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=0:a=1[o]','-map','[o]','ses_on.wav'])
    parts.insert(0, 'p0.mp4'); SES = 'ses_on.wav'
    times = [(s, t, a+off, b+off) for s, t, a, b in times]; V += off
    print(f'ön gösterim: {oa:.2f}-{ob:.2f} ({off:.2f} sn)')
open('list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','list.txt','-c','copy','video.mp4'])
T = dur('video.mp4')
def ts(x): x=max(x,0); return f"{int(x//3600)}:{int(x%3600//60):02d}:{x%60:05.2f}"
def esc(t): return t.replace('\n','\\N')
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Alt,DejaVu Serif,62,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,1,0,0,0,100,100,0,0,1,5,2,2,90,90,330,1
Style: Baslik,DejaVu Serif,118,&H0080D8F0,&H00FFFFFF,&H00101010,&H96000000,1,0,0,0,100,100,4,0,1,7,4,8,60,60,250,1
Style: Kanal,DejaVu Serif,54,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,0,1,0,0,100,100,2,0,1,4,2,8,60,60,400,1
Style: Son,DejaVu Serif,70,&H0080D8F0,&H00FFFFFF,&H00101010,&H96000000,1,0,0,0,100,100,2,0,1,5,3,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ass += f"Dialogue: 1,{ts(off)},{ts(off+3.0)},Baslik,,0,0,0,,{{\\fad(300,400)}}{spec['title']}\n"
ass += f"Dialogue: 1,{ts(off)},{ts(off+3.0)},Kanal,,0,0,0,,{{\\fad(300,400)}}Taşlar da Konuşur\n"
if on: ass += f"Dialogue: 0,{ts(0)},{ts(off)},Alt,,0,0,0,,{esc(on.get('yazi', on['metin']))}\n"
for k,(sc,text,a,b) in enumerate(times):
    nxt = times[k+1][2] if k+1 < len(times) else T
    # uzun cümleyi iki satıra böl
    w = text.split()
    if len(text) > 34:
        best = min(range(1,len(w)), key=lambda j: abs(len(' '.join(w[:j]))-len(' '.join(w[j:]))))
        text = ' '.join(w[:best]) + '\n' + ' '.join(w[best:])
    ass += f"Dialogue: 0,{ts(a-0.05)},{ts(min(b+0.4,nxt-0.02))},Alt,,0,0,0,,{esc(text)}\n"
ass += f"Dialogue: 1,{ts(V+0.1)},{ts(T)},Son,,0,0,0,,{{\\fad(300,0)}}{esc(spec['end'])}\n"
open('subs.ass','w',encoding='utf-8').write(ass)
run(['ffmpeg','-y','-loglevel','error','-i','video.mp4','-i',SES,'-i','music.mp3','-filter_complex',
     f"[1:a]aresample=48000,apad[v];[2:a]aresample=48000,volume=0.16,afade=t=in:d=1.5,afade=t=out:st={T-2.5:.2f}:d=2.5[m];"
     f"[v][m]amix=inputs=2:duration=first:normalize=0,atrim=0:{T:.3f},loudnorm=I=-15:TP=-1.5[a];"
     f"[0:v]ass=subs.ass,fade=t=out:st={T-0.6:.2f}:d=0.6[vv]",
     '-map','[vv]','-map','[a]','-c:v','libx264','-profile:v','main','-preset','medium','-crf','20','-pix_fmt','yuv420p',
     '-c:a','aac','-b:a','160k','-ar','48000','-movflags','+faststart','final.mp4'])
print('final:', dur('final.mp4'), 'sn')
