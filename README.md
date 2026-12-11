# Taşlar da Konuşur: Instagram Reels Robotu

Her gün 18:00'de (Türkiye saati) bir Reel paylaşır. GitHub Actions üzerinde çalışır.
Aksoy Kardeşler robotundan bağımsızdır: ayrı repo, ayrı Instagram anahtarı, ayrı paylaşım kaydı.

- Saat: `kanal/slotlar.txt` (değiştirirsen `tests/test_saat_kapisi.py` içindeki `test_slot_dosyasi` testini de güncelle)
- Bölümler: `episodes/NNN_slug.json` (`id`, `title`, `caption`, `hashtags`, `sahneler`; isteğe bağlı `video_url`)
- Video: `videos/NNN.mp4`, bölümdeki `video_url` ya da `kaynak-NNN` Release'i
- Yayın kilidi: `assets/yayinda` dosyası yokken robot hiçbir şey paylaşmaz
- Hesap kilidi: anahtar `IG_USERNAME` hesabına ait değilse paylaşmaz

Kurulum adımları: [docs/KURULUM.md](docs/KURULUM.md)
