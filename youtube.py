#!/usr/bin/env python3
"""YouTube Shorts yükleyici (resmî YouTube Data API v3). Yalnızca standart kütüphane.

Gerekli secret'lar: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
  (OAuth kapsamları: youtube.upload ve youtube.readonly)
İsteğe bağlı variable: YT_PRIVACY = public | unlisted | private (varsayılan public)

CLI:
  python youtube.py test     # anahtarı yeniler, kanal adını yazar, YÜKLEME YAPMAZ
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"


class YTHata(Exception):
    pass


def _istek(url, veri=None, basliklar=None, yontem=None, zaman_asimi=120):
    istek = urllib.request.Request(url, data=veri, headers=basliklar or {}, method=yontem)
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        govde = e.read().decode(errors="replace")
        try:
            hata = json.loads(govde).get("error", {})
            mesaj = hata.get("message") if isinstance(hata, dict) else None
            mesaj = mesaj or json.loads(govde).get("error_description") or str(hata)
        except ValueError:
            mesaj = govde[:300]
        raise YTHata(f"HTTP {e.code}: {mesaj}") from None


def erisim_anahtari():
    eksik = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k)]
    if eksik:
        raise YTHata("Eksik secret: " + ", ".join(eksik))
    veri = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"].strip(),
        "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["YT_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token",
    }).encode()
    _, _, govde = _istek(TOKEN_URL, veri, {"Content-Type": "application/x-www-form-urlencoded"}, "POST")
    return json.loads(govde)["access_token"]


def kanal(token):
    q = urllib.parse.urlencode({"part": "snippet", "mine": "true"})
    _, _, govde = _istek(f"{API}/channels?{q}", basliklar={"Authorization": f"Bearer {token}"})
    items = json.loads(govde).get("items", [])
    if not items:
        raise YTHata("Bu Google hesabına bağlı YouTube kanalı bulunamadı (yetki verirken doğru kanalı seçtin mi?)")
    s = items[0]["snippet"]
    return s.get("title", ""), s.get("customUrl", "")


def yukle(video_yolu, baslik, aciklama, etiketler=(), gizlilik="public", token=None):
    """Resumable upload. Dönüş: video id."""
    token = token or erisim_anahtari()
    meta = {
        "snippet": {
            "title": baslik[:100],
            "description": aciklama[:4900],
            "tags": [t.lstrip("#") for t in etiketler][:15],
            "categoryId": "24",
            "defaultLanguage": "tr",
            "defaultAudioLanguage": "tr",
        },
        "status": {
            "privacyStatus": gizlilik,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        },
    }
    boyut = os.path.getsize(video_yolu)
    q = urllib.parse.urlencode({"uploadType": "resumable", "part": "snippet,status"})
    _, bas, _ = _istek(f"{UPLOAD}?{q}", json.dumps(meta).encode(), {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4",
        "X-Upload-Content-Length": str(boyut),
    }, "POST")
    konum = bas.get("Location") or bas.get("location")
    if not konum:
        raise YTHata("Yükleme adresi alınamadı")
    son = None
    for deneme in range(3):
        try:
            with open(video_yolu, "rb") as f:
                _, _, govde = _istek(konum, f.read(), {
                    "Authorization": f"Bearer {token}", "Content-Type": "video/mp4"}, "PUT", zaman_asimi=600)
            return json.loads(govde)["id"]
        except YTHata as e:
            son = e
            if not any(k in str(e) for k in ("HTTP 5", "timed out")):
                raise
            time.sleep(10 * (deneme + 1))
    raise son


def main(argv):
    komut = argv[1] if len(argv) > 1 else "test"
    try:
        if komut == "test":
            token = erisim_anahtari()
            ad, url = kanal(token)
            print(f"OK YouTube kanalı: {ad} {url} | gizlilik: {os.environ.get('YT_PRIVACY') or 'public'}")
            print("Bağlantı testi başarılı. Yükleme yapılmadı.")
        else:
            print("kullanım: youtube.py test")
            return 2
    except YTHata as e:
        print(f"HATA: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
