# Türk IPTV Desktop — Gizlilik ve Veri Kullanımı

**Veri sorumlusu / iletişim:** ERDEM SAMAT — [35erenevim35@gmail.com](mailto:35erenevim35@gmail.com)

Bu kısa bilgilendirme, Windows uygulamasının mevcut teknik davranışını açıklar; hukuki danışmanlık veya KVKK uyum garantisi değildir.

## Uygulama hangi bilgileri kullanır?

Uygulamada üyelik veya kullanıcı hesabı yoktur. Mevcut kaynak kodda geliştiriciye gönderilen özel analiz/telemetri veya reklam sistemi görülmemektedir. Uygulama; liste ve kaynak bilgilerini `library.json`, ayarları `settings.json`, bazı kullanım bilgilerini `usage.json` dosyasında, bilgisayarınızdaki `%APPDATA%\TurkIPDesktop` klasöründe saklar. `TURKIPTV_DATA` ortam değişkeni tanımlıysa özel konum kullanılır. Bu dosyalar uygulama tarafından şifrelenmez.

Kaydettiğiniz M3U/Xtream liste adresleri ve Xtream sunucu, kullanıcı adı ve parola bilgileri yerel dosyalarda bulunabilir. Bazı yayın adresleri de bu bilgileri içerebilir. Kendi listenizi yenilediğinizde, onardığınızda veya yayın açtığınızda ilgili adres sağlayıcınıza gönderilir; sağlayıcı bağlantı IP adresinizi ve istek bilgilerini görebilir.

## Uygulama internete nerelere bağlanır?

Güncelleme ve uygulama dosyaları için GitHub (`raw.githubusercontent.com`, `codeload.github.com`); uygun bir FFmpeg uygulaması bilgisayarda bulunamazsa, FFmpeg bileşenini açılışta indirmek için GitHub Releases (`github.com`); kanal listeleri için `tr-tv.merihfiliz.workers.dev` ve `iptv-org.github.io`; EPG için `epgshare01.online` ve GitHub; onarım için `onureroz.com` kullanılabilir. Ayrıca sizin eklediğiniz liste, Xtream ve yayın adreslerine bağlanılır.

FFmpeg indirmesi yalnızca bilgisayarda uygulamanın kullanabileceği bir FFmpeg bulunmadığında yapılır. Yaklaşık 82 MiB boyutundaki arşiv açılmadan önce sabitlenmiş SHA-256 özetiyle doğrulanır; indirilen bileşen kullanıcıya ait yerel uygulama verisi klasörüne kurulur. İndirme başarısız olursa uygulama açılır, ancak codec dönüştürme ve Durdur-İzle özellikleri kullanılamayabilir.

Bu hizmetlerin sunucuları bağlantı sırasında IP adresinizi, bağlantı zamanını ve istenen adres gibi teknik bilgileri görebilir. Sunucuların kayıtları ve saklama süreleri ilgili hizmet sağlayıcıların kendi uygulamalarına tabidir; geliştirici bunları yönetmez.

## Bilgileri nasıl silebilirim?

Tek bir listeyi uygulamadaki liste yönetiminden silebilirsiniz. Uygulamayı kapatıp `%APPDATA%\TurkIPDesktop` klasörünü silmek, bu klasördeki yerel listeleri, ayarları ve kullanım bilgilerini kaldırır. Özel `TURKIPTV_DATA` konumu kullanıyorsanız o klasörü silin. İndirilen FFmpeg bileşenini kaldırmak için `%LOCALAPPDATA%\TurkIPDesktop\ffmpeg` klasörünü silebilirsiniz. Bu işlem, daha önce bağlandığınız hizmet sağlayıcıların kendi sunucu kayıtlarını silmez.

Gizlilik soruları ve kişisel veri talepleri için yukarıdaki e-posta adresine yazabilirsiniz.

**Yasal not:** Hukuki işleme sebepleri, veri sorumlusu sıfatı ve yurt dışına veri aktarımı gibi konuların yayımdan önce bilişim hukuku uzmanıyla ayrıca değerlendirilmesi gerekir.
