# HireTrack — <hafta numarası>. hafta backlog'u

**PM / hazırlayan:** Efe Emin Uzundemir<br/>
**Hafta / dönem:** <proje haftası; pazartesi–pazar tarihleri><br/>
**Oluşturma / son güncelleme:** <gerçek tarihler><br/>
**Plan durumu:** <taslak / PM tarafından kesinleştirildi; tarihli karar kaynağı><br/>
**Başlangıç / güncel main:** <uzak commit SHA ve kontrol tarihi><br/>
**İncelenen entegrasyon:** <dal adı, commit SHA ve kontrol tarihi><br/>
**Main'e aktarım:** <onay bekliyor / gerçekleşti; gerçek PR ve merge SHA><br/>
**Ekip planı:** <ilgili haftanın plan bağlantısı><br/>
**Önceki kapanış / backlog:** <kaynak bağlantıları><br/>
**GitHub Project:** <doğrulanmış URL veya erişim engeli>

## Kullanım ve durum kuralları

Bu şablondan `docs/reports/backlog/WEEK_XX_BACKLOG.md` oluşturun; göreli
bağlantıları hedef klasöre göre yeniden hesaplayın. Şablon yer tutucularını
gerçek bilgilerle değiştirin; bilinmeyeni uydurmak yerine
belirsizliği, sahibini ve çözüm adımını yazın. Şablondaki altı kişi kapasite
satırları örnektir, atanmış görev veya çalışma beyanı değildir.

- PM ekip planı haftanın amacı, önceliği ve iş sırasını; bu backlog görevlerin
  ayrıntısını tutar. Aynı görev ID'leriyle bağlayın. Kişisel raporun yerine geçmez;
  üyeler kendi [haftalık raporlarını](WEEKLY_REPORT_TEMPLATE.md) günceller.
- Yeni görevler için mevcut düzende kullanılmamış ID seçin (`W<hafta>-<sıra>`).
  Devreden görevlerin özgün ID ve issue bağlantısını koruyun; alt görevlere
  ayrı ID verirseniz üst görevle ilişkisini belirtin. Gereksinim ve karar
  ID'lerini görev ID'siyle karıştırmayın.
- Her işin tek sorumlusu olsun; katkı ve inceleme sahiplerini ayrıca yazın.
  Öncelik: `P0` teslimi/kritik yolu bloke eden, `P1` haftanın ana hedefi,
  `P2` kapasite kalırsa yapılacak iş. Efor tahmindir ve test/review'u içerir.
- Durum: `Backlog`, `Ready`, `In Progress`, `In Review`, `Blocked`, `Done`.
  Yeni iş `Backlog` olarak başlar; önkoşulları karşılanan planlı iş `Ready`
  olur. `Done` için kabul ve gerekli inceleme/test kanıtı gerekir. Merge,
  fixture başarısı veya sahibin beyanı tek başına tamamlanma değildir.
  `main` teslimi gereken iş yalnız entegrasyon dalına alındıysa `In Review`
  olarak kalır; son PM onayı ve `main` birleşmesinden önce kapatılmaz.
- GitHub güncellemesi yapılamadıysa yerel durum ile uzaktaki son doğrulanmış
  durumu ayrı kaydedin. Kayıt yokluğundan Project/issue yokluğu sonucu çıkarmayın.

## 1. Haftanın görev listesi

| Görev ID / başlık | Gereksinim / UC | PERT paketi | Sorumlu | Katkı / inceleme | Öncelik | Tahmini efor (saat) | Hedef tarih | Bağımlılık / karar ID | Durum | Issue / Project |
|---|---|---|---|---|---|---|---|---|---|---|
| <ID — somut iş> | <FR/NFR/UC veya PM/ders işi ve kaynağı> | <A–I veya gerekçeli uygulanamaz> | <tek kişi> | <ilgili üyeler> | <P0/P1/P2> | <tahmin> | <tarih> | <ID veya yok> | Backlog | <URL veya engel> |

## 2. Görev kartları

Her görev için aşağıdaki kartı çoğaltın; listeyle ortak ID kullanın.

### <Görev ID> — <başlık>

**Kaynak ve amaç:** <haftalık hedef / gereksinim bağlantısı ve çözülen ihtiyaç><br/>
**Beklenen çıktı:** <somut kod, belge, karar, test veya ortam kanıtı><br/>
**İş adımları:** <uygulanabilir adımlar ve kapsam sınırı><br/>
**Katılım:** <sorumlu; katkı ve gerekli inceleme sahipleri><br/>
**Başlama koşulu:** <bağımlılık / karar ve kapanış kanıtı; yoksa yok>

**Kabul kriterleri:**

- <Gözlenebilir sonuç; gerekiyorsa başarı ve hata/yetki davranışı.>
- <İlgili insan incelemesi, sözleşme uyumu veya teslim kanıtı.>

| Planlanan kontrol | Ortam / önkoşul | Beklenen sonuç | Gerçek tarih / commit | Gerçek sonuç / kanıt | Doğrulama sınırı |
|---|---|---|---|---|---|
| <test komutu / belge veya insan incelemesi> | <sürüm / bağımlılık> | <ölçülebilir kabul> | Henüz çalıştırılmadı | Kanıt bekleniyor | <API, fixture, mock veya canlı ortam ayrımı> |

**Entegrasyon PR / review / merge:** <gerçek URL, hedef dal, head/merge SHA ve review kanıtı><br/>
**Main teslimi:** <bekliyor veya son entegrasyon PR'ı, gerçek merge SHA ve tarih><br/>
**Project senkronizasyonu:** <öğe URL'si; doğrulanan durum ve tarih veya erişim engeli><br/>
**Açık risk / blokaj:** <ID, sahibi ve sonraki adım; yoksa yok><br/>
**Kabul sonucu:** <bekliyor / kısmi / kabul; karar sahibi, tarih ve kanıt>

## 3. Devreden ve ertelenen işler

| Özgün görev / issue | Geldiği hafta | Devir / erteleme nedeni | Sorumlu | Kalan çıktı | Bu haftaya alındı mı? | Sonraki adım / hedef tarih | Kaynak kanıt |
|---|---|---|---|---|---|---|---|
| <özgün ID / URL> | <hafta> | <eksik kabul, blokaj veya kapasite> | <kişi> | <tamamlanmamış bölüm> | <evet / hayır; gerekçe> | <adım ve tarih> | <önceki kapanış / karar> |

## 4. Blokaj ve ortak kararlar

| Blokaj / karar ID | Soru ve mevcut öneri | Etkilenen görevler | Çözüm sahibi | Gerekli onay sahipleri | Hedef tarih | Durum / karar kanıtı |
|---|---|---|---|---|---|---|
| <özgün ID> | <sorun; öneri onay değildir> | <görev ID'leri> | <kişi> | <ilgili üyeler> | <tarih> | <açık / tarihli onay bağlantısı> |

Ortak kararın ana kaydı [karar kuyruğudur](../decisions.md); burada ilgili
kayda bağlayın. Onay bekleyen seçimi kesinleşmiş uygulama şartı yapmayın.

## 5. Kişi bazlı kapasite

| Üye | Haftalık kapasite (saat) | Görev ID'leri | Planlanan toplam efor | Kalan / aşım | Kapasite kararı / erteleme |
|---|---|---|---|---|---|
| Efe | 15–20; net kapasite teyit edilecek | <ID'ler> | <saat> | <saat> | <PM, test ve review dahil> |
| Oğuzhan | 15–20; net kapasite teyit edilecek | <ID'ler> | <saat> | <saat> | <gerekçe> |
| Barkın | 15–20; net kapasite teyit edilecek | <ID'ler> | <saat> | <saat> | <gerekçe> |
| Kaan | 15–20; net kapasite teyit edilecek | <ID'ler> | <saat> | <saat> | <gerekçe> |
| Umut | 15–20; net kapasite teyit edilecek | <ID'ler> | <saat> | <saat> | <gerekçe> |
| Emirhan | 15–20; net kapasite teyit edilecek | <ID'ler> | <saat> | <saat> | <gerekçe> |

Net kapasite bilinmiyorsa 15 saat üzerinden temkinli planlayın; ek 5 saati
kesin kapasite saymayın. Katkı/review eforunu ilgili kişiye de paylaştırın,
aynı eforu iki kez toplamayın. Aşımı PM kararı olmadan kesinleştirmeyin.

## 6. Tarihli değişiklik ve GitHub takip kaydı

| Tarih | Görev / PR | Yerel değişiklik | Issue / Project işlemi ve doğrulanan sonuç | Reviewer isteği / sonucu | Erişim engeli / sonraki adım |
|---|---|---|---|---|---|
| <gerçek tarih> | <ID / URL> | <önceki → yeni durum; gerekçe> | <URL, gerçek sonuç veya yapılmadı> | <doğrulanmış hesap ve tarih / uygulanamaz> | <sahip / adım> |

Project yönetim sahibi Emirhan'dır; PM adına yapılan işlemleri bu kayıtta
izleyin. Reviewer isteği, review sonucu ve kabul aynı şey değildir. Yeniden
çalıştırmada aynı issue veya isteği çoğaltmayın. Sır, gerçek aday verisi ve
ham AI yanıtı hiçbir alana yazılmaz.
