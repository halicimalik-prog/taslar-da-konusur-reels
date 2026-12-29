#!/usr/bin/env python3
"""Kanal istatistikleri: SADECE OKUR, hiçbir şey paylaşmaz.
Hesap (takipçi, gönderi sayısı) + son Reels'lerin izlenme/erişim/beğeni/yorum/paylaşım/kaydetme sayıları.
Çıktı: ekrana tablo + state/istatistik.json (workflow bunu commit etmez, artifact olarak yükler).
"""
import json
import os
import sys

from publisher import IGHata, ortamdan

METRIKLER = ["views", "reach", "likes", "comments", "shares", "saved",
             "total_interactions", "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]


def guvenli(f, *a, **k):
    try:
        return f(*a, **k), None
    except IGHata as e:
        return None, str(e)[:200]


def main():
    y = ortamdan()
    hesap, hata = guvenli(y._get, y.uid, fields="username,followers_count,follows_count,media_count")
    if hata:
        print("HESAP OKUNAMADI:", hata)
        return 1
    print(f"HESAP @{hesap.get('username')} | takipçi {hesap.get('followers_count')} | "
          f"takip {hesap.get('follows_count')} | gönderi {hesap.get('media_count')}")

    liste, hata = guvenli(y._get, f"{y.uid}/media",
                          fields="id,caption,media_product_type,timestamp,permalink,like_count,comments_count",
                          limit=int(os.environ.get("ADET", "20")))
    if hata:
        print("GÖNDERİLER OKUNAMADI:", hata)
        return 1

    sonuc = {"hesap": hesap, "gonderiler": []}
    ilk_hata = None
    for m in liste.get("data", []):
        baslik = (m.get("caption") or "").split("\n")[0][:40]
        degerler = {}
        ins, hata = guvenli(y._get, f"{m['id']}/insights", metric=",".join(METRIKLER))
        if hata:
            ilk_hata = ilk_hata or hata
            # bazı metrikler eski gönderilerde yok: tek tek dene
            for met in METRIKLER:
                r, h = guvenli(y._get, f"{m['id']}/insights", metric=met)
                if r:
                    for d in r.get("data", []):
                        degerler[d["name"]] = (d.get("values") or [{}])[0].get("value")
        else:
            for d in ins.get("data", []):
                degerler[d["name"]] = (d.get("values") or [{}])[0].get("value")
        kayit = {"tarih": m.get("timestamp", "")[:16], "baslik": baslik, "tur": m.get("media_product_type"),
                 "link": m.get("permalink"), "begeni": m.get("like_count"), "yorum": m.get("comments_count"),
                 **degerler}
        sonuc["gonderiler"].append(kayit)
        izl = degerler.get("views", "?")
        ort = degerler.get("ig_reels_avg_watch_time")
        ort = f"{ort/1000:.1f}sn" if isinstance(ort, (int, float)) else "?"
        print(f"{kayit['tarih']} | {baslik:40} | izlenme {izl} | erişim {degerler.get('reach','?')} | "
              f"beğeni {kayit['begeni']} | yorum {kayit['yorum']} | paylaşım {degerler.get('shares','?')} | "
              f"kaydetme {degerler.get('saved','?')} | ort.izleme {ort}")

    if ilk_hata:
        print("INSIGHTS HATASI (ilk):", ilk_hata.replace(os.environ.get("IG_ACCESS_TOKEN", "x") or "x", "***"))
    # RAKİPLER (kanal/rakipler.txt): business_discovery ile herkese açık sayılar, SADECE OKUR
    sonuc["rakipler"] = {}
    if os.path.exists("kanal/rakipler.txt"):
        for ad in [x.strip().lstrip("@") for x in open("kanal/rakipler.txt", encoding="utf-8") if x.strip()]:
            alan = (f"business_discovery.username({ad}){{username,followers_count,media_count,"
                    "media.limit(25){caption,like_count,comments_count,timestamp,media_product_type,permalink}}")
            r, h = guvenli(y._get, y.uid, fields=alan)
            if h:
                print(f"RAKİP @{ad} OKUNAMADI:", h.replace(os.environ.get("IG_ACCESS_TOKEN", "x") or "x", "***"))
                continue
            bd = r.get("business_discovery", {})
            print(f"RAKİP @{ad} | takipçi {bd.get('followers_count')} | gönderi {bd.get('media_count')}")
            sonuc["rakipler"][ad] = bd
            for m in bd.get("media", {}).get("data", []):
                cap = (m.get("caption") or "").replace("\n", " ")[:160]
                print(f"RAKİP {m.get('timestamp','')[:10]} | {m.get('media_product_type')} | beğeni {m.get('like_count')} | "
                      f"yorum {m.get('comments_count')} | {m.get('permalink')} | {cap}")
    os.makedirs("state", exist_ok=True)
    with open("state/istatistik.json", "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
