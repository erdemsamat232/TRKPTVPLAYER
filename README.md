# 📺 TRKPTVPLAYER - Android ve Windows IPTV Player

TRKPTVPLAYER, Android ve Windows için aynı IPTV sistemi altında kanal, canlı yayın, EPG ve otomatik güncelleme sunar. YouTube canlı yayınları, M3U listeleri ve EPG yayın akışı GitHub otomasyonu ile yenilenir.

## 📦 Masaüstü Uygulaması

Yeni Windows sürümünün tek kanonik paketi:

- **[`TurkIPTV_Desktop_Tasinabilir/`](./TurkIPTV_Desktop_Tasinabilir/)**
- İndirip açmak için bu klasördeki `TurkIPTV_Desktop.exe` dosyasını kullanın.
- Paket güncellemeleri yalnızca bu klasöre yapılır; eski kök klasörleri ve başka masaüstü EXE kopyaları tutulmaz.

## 📱 Android Uygulaması

Android kaynakları [`app/`](./app/) klasöründe bulunur.

## 🌟 Öne Çıkan Özellikler

- **📱 Android Native & Compose:** Jetpack Compose ve ExoPlayer / Media3 tabanlı yüksek performanslı IPTV oynatıcı.
- **🖥️ Windows Masaüstü:** Taşınabilir ve tek klasörlü `TurkIPTV_Desktop.exe` paketi.
- **🔄 Otomatik GitHub Actions Otomasyonu (`update-iptv.yml`):** Her 6 saatte bir `yt-dlp` ile kanalların canlı yayın `.m3u8` bağlantılarını ve EPG rehberini otomatik yeniler.
- **📺 Türkiye Canlı Kanalları & Radyolar:** TRT, ATV, Kanal D, Show TV, Star TV, TV8, NTV, CNN Türk, Sözcü TV, Habertürk, Halk TV, A Spor, TRT Spor ve popüler radyolar ön yüklü.
- **🛠️ AI Agent Skilleri Entegre:** `android-controller-editor`, `up-to-date-code-finder-downloader`, `cloud-composio-integrator` ve `session-startup-controller` skilleri aktif.

---

## 🔗 Canlı Bağlantılar

- **Canlı M3U Oynatma Listesi:** [`public/tr.m3u`](./public/tr.m3u)
- **EPG Rehberi:** [`public/guide.xml`](./public/guide.xml)
- **Versiyon Bilgisi:** [`public/version.json`](./public/version.json)

---

## 👤 Geliştirici
* **GitHub:** [@erdemsamat232](https://github.com/erdemsamat232)
* **İletişim:** 35erenevim35@gmail.com
