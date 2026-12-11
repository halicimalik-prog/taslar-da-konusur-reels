# Kurulum

1. Instagram'da yeni hesabı aç ve profesyonel hesaba (İçerik üretici) geçir.
2. developers.facebook.com üzerinde Instagram ürünü olan uygulamaya yeni hesabı bağla.
   İzinler: `instagram_business_basic`, `instagram_business_content_publish`.
3. **Yeni hesap için** anahtar üret, Instagram User ID'yi not al. Aksoy Kardeşler'in anahtarını kullanma.
4. Bu repoda Settings → Secrets and variables → Actions:
   - Secrets: `IG_USER_ID`, `IG_ACCESS_TOKEN`
   - Variables: `IG_USERNAME` (başında @ olmadan)
   - İsteğe bağlı secret: `GH_PAT` (anahtarın otomatik yenilenmesi için, yalnızca bu repoda "Secrets: write")
5. Actions → Robot → Run workflow → `test`. Paylaşım yapmaz.
6. İlk bölüm hazır olunca `assets/yayinda` dosyasını ekle, sonra `nabiz` görevini bir kere çalıştır.
