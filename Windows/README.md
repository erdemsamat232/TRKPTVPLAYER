# Türk IPTV Desktop — Windows

Windows uygulaması bu klasördeki `TurkIPTV_Desktop.exe` dosyasıyla çalışır.

## Gizlilik

Uygulamanın internet bağlantıları, bilgisayarda tuttuğu dosyalar ve verileri silme yolu için [Gizlilik ve Veri Kullanımı Bildirimi](./_internal/GIZLILIK_BILDIRIMI.md) sayfasına bakın.

## FFmpeg codec bileşeni

Uygulama açılırken bilgisayarda kullanılabilir bir FFmpeg bulunup bulunmadığını kontrol eder. Bulunamazsa yaklaşık 82 MiB boyutundaki sabitlenmiş Windows LGPL shared paketi GitHub Releases üzerinden indirir, SHA-256 değerini doğrular ve kullanıcı klasörüne kurar. Bu işlem için yönetici izni gerekmez. İndirilen paketin `LICENSE.txt` dosyası `%LOCALAPPDATA%\TurkIPDesktop\ffmpeg\N-131247-g98908e3a4e\LICENSE.txt` konumunda saklanır.

Kullanılan paket ve kaynak bilgileri için [FFmpeg bileşen bildirimine](./FFMPEG_NOTICE.txt) bakın.

Uygulamayı `C:\Program Files` altına kurduysanız, uygulama güncellemelerinde Windows yönetici izni isteyebilir.
