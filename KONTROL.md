# HireTrack — Pazar kontrolü ve gelecek hafta planlama promptu

## Kullanım ve yetki

Bu dosya, PM Efe Emin Uzundemir'in tekrar kullanılabilir çalışma talimatıdır.
**“KONTROL.md'yi uygula”** denildiğinde aşağıdaki süreci yürüt. Yalnız bu
promptun veya şablonların düzenlenmesi istendiğinde süreci başlatma.
İsteğe bağlı bir tarih veya hafta verilirse onu kullan; aksi halde
Europe/Istanbul saatine göre bugünün içinde bulunduğu pazartesi–pazar dönemini
değerlendir. Proje hafta numarasını [personel planından](docs/PERSONEL_PLAN.md)
doğrula; ISO hafta numarasıyla karıştırma. Tarih plan dönemi dışındaysa PM'ye sor.

Entegrasyon dalı: **`docs/weekly-pm-control`**. Bu dalı koru; kişi işleri,
PM belgeleri ve bütünleşik kontroller önce burada toplanır. Kişi PR'larını
veya dallarını doğrudan `main`e birleştirme. `main` yalnız son bölümdeki
toplu inceleme ve PM'nin açık son onayından sonra güncellenir.

Sıra: **güncel bağlam → açık PR'ları entegrasyon dalına alma → kalan kişi
dalları → entegrasyon dalında kontroller → haftalık kapanış ve yeni plan/backlog
→ GitHub takibi → PM'nin son onayı → entegrasyon PR'ını main'e alma.**
Merge öncesi inceleme değişikliğin alınabilirliğini, merge sonrası inceleme ise
haftalık hedeflerin karşılanmasını değerlendirir.

PM bu akış için dal birleştirme ve push, issue oluşturma/güncelleme,
kanıtlanan işleri kapatma, ilgili Project alanlarını güncelleme ve ekip içinden
reviewer isteme yetkisi vermiştir. Açık PR'ların merge'i için aşağıdaki
PR bazlı PM onayını al. PR'sız kişi dallarının inceleme sonrası doğrudan
merge'i, PM'nin [AGENTS.md](AGENTS.md) içindeki normal PR kuralına verdiği
bu akışa özgü istisnadır. Bu istisna eksik test veya ortak ürün kararını
onaylamaz. Ekip mesajı/e-posta, canlı dağıtım, PDF dönüşümü ve dış ders teslimi
bu akışa dahil değildir. Başka biri adına review veya onay üretme.

## 1. Güncel bağlamı kur

1. `AGENTS.md`, çalışma ağacı, mevcut dal ve uzak depo adresini kontrol et.
   Kullanıcının değişikliklerini koru; bunları commit veya merge kapsamına
   katma. Bu akışta hazırlanan dosyaları önce yalnız bu dosyalardan oluşan
   commit ile koru; başka değişiklikler varsa temiz, ayrı worktree kullan.
   Otomatik stash, reset, force push veya dal silme yapma.
2. `origin` verilerini fetch et; yerel/uzak `main`, entegrasyon dalı ve ilgili
   yakın geçmişi karşılaştır. Mevcut entegrasyon dalını yeniden oluşturma veya
   sıfırlama; birikmiş işleri koru. Uzak dal varsa ayrışmayı normal merge ile
   uzlaştır; yoksa mevcut yerel dalı açık hedefle uzak aynı ada push et.
   Güncel `origin/main`i entegrasyon dalına alıp etkilenen kontrolleri çalıştır.
   Başlangıç `main` ve entegrasyon SHA'larını kaydet. Uzak erişim yoksa yerel
   bazla geçici inceleme yapabilirsin, ancak uzak entegrasyon tamamlandı deme.
3. [Belge indeksinden](docs/README.md) mevcut haftanın ekip planını, kişisel
   raporlarını, backlog'unu ve önceki kapanışı bul. Eski adlandırmalı
   raporları da incele; kırık bağlantıda taşınmış dosyayı araştır.
4. [Personel planı](docs/PERSONEL_PLAN.md), [ortak kararlar](docs/decisions.md),
   [syllabus](docs/CMPE331/syllabus.md), [charter](docs/CMPE331/CHARTER.md),
   [PERT](docs/CMPE331/pert_chart.plantuml) ve
   [Gantt](docs/CMPE331/gantt_chart.plantuml) üzerinden sahipleri, kabul
   ölçütlerini, teslimleri ve bağımlılıkları çıkar. Belge çatışmasında varsa
   tarihli yetkili kararı kullan; çözülmemiş çatışmayı sorumlusuna/PM'ye getir.
5. Altı üyenin `efe_feat`, `oguzhan_feat`, `barkin_feat`, `kaan_feat`,
   `umut_feat`, `emirhan_feat` uzak dallarını, `main` ve entegrasyon dalı
   hedefli PR'larını listele. Eksik dalı yok sayma; erişim/yokluk durumunu belirt. Diğer dalları
   yalnız haftalık teslim veya PR referansı varsa incele. Önceden birleşmiş,
   kapalı fakat birleşmemiş ve hâlâ açık işleri birbirinden ayır.

## 2. Önce açık PR'ları değerlendir ve birleştir

1. Bağımlılık sırasını belirle; bağımsız işlerde kritik yol, blokaj açma etkisi
   ve bekleyen incelemelere öncelik ver. Draft PR'ı hazır kabul etme.
2. `main` hedefli kişi PR'ının önce özgün hedefini ve diff'ini kaydet; aynı
   PR'ın hedefini `docs/weekly-pm-control` yap ve GitHub sonucunu doğrula.
   Yeni PR açarak mevcut tartışmayı kaybetme. Hedef değiştirme yetkisi yoksa
   PR'ı beklet; `main`e merge ederek veya PR'sız dal yolu ile engeli aşma.
   Hedef değişiminden sonra diff'i ve review/check durumunu yeniden oku;
   kapanan/eski tartışmaları yeni hedef için onay sayma.
3. Her PR'ın güncel head SHA'sı ve hedef entegrasyon SHA'sı için diff'i, ilgili
   gereksinim/use case/API sözleşmesini, test kapsamını, CI sonuçlarını,
   insan review'larını ve açık tartışmaları kontrol et. Uygunsa mevcut kod
   inceleme skill'ini kullan. Gereksinimle ilgisiz kapsamı ve önemli bulguları
   dosya/satır ve beklenen davranışla belirt.
4. Değişen alanın ilgili kontrollerini çalıştır. Önceden var olan başarısız
   kabul senaryolarını yeni regresyondan ayır; gerekli kontroller başarısız
   veya belirsizse merge önerme. CI'nin mevcut head'e ait olduğunu doğrula.
   CI tetikleyicilerinin entegrasyon hedefini kapsadığını kontrol et; eski
   `main` hedefinin yeşil sonucunu yeni birleşimin kanıtı sayma. Eksik tetikleme
   için uygun CI düzenlemesini incelemeye hazırla; zorunlu check'i atlama.
5. İlgili ekip üyelerinden reviewer iste; doğrulanmış hesap eşleşmesi kullan.
   Kendi PR'ına review istenemeyeceğini ve GitHub'ın yazarın kendi PR'ını
   onaylamasına izin vermeyebileceğini gözet. Hesap veya yetki belirsizse
   kaydet, tahminle başka hesaba istek gönderme.
6. PM'ye PR numarası, kapsam, güncel head ve hedef, bulgular, test/CI sonucu, eksik
   review/karar ve merge önerisini kısa bir tabloyla sun. **Her PR için açık
   PM kararı bekle; sessizlik onay değildir.** PM'nin aynı çalıştırmada o
   commit için verdiği kararı tekrar isteme. Bağımsız incelemelerle devam et.
7. Onay kaynağını tarih ve commit ile kaydet. GitHub review kaydını yalnız
   mevcut kimlik ve yetkiyle yap; sohbet onayını mevcut GitHub review'u diye
   gösterme. Platform onayı/branch protection eksikse bunları aşma; engeli
   raporla. Ortak karar için gerekli diğer sahiplerin onayı ayrıca aranır.
8. Merge öncesi head ve hedefi yeniden oku. Değişmişlerse etkilenen diff ve
   kontrolleri yenile; yeni head için PM kararını yenile. Hazır PR'ı GitHub
   üzerinden yalnız entegrasyon dalına merge commit ile birleştir. Bu yöntem
   kapalıysa ayarları değiştirmeden blokajı kaydet. PR URL'si, özgün/son hedef,
   kaynak SHA ve merge SHA'yı kaydet. Bu kayıt henüz `main`e alınma kanıtı değildir.

## 3. PR'sız kişi dallarını entegre et

- Açık PR'lardan sonra uzak dalları yeniden karşılaştır. Entegrasyon dalında zaten
  bulunan değişiklikleri tekrar alma; yalnız geride olan dalı merge etme.
  Squash/cherry-pick nedeniyle eşdeğer farklar varsa içerik eşdeğerliğini doğrula.
- Kalan her dalı aynı gereksinim, diff ve ilgili test incelemesinden geçir.
  Kapalı ve birleşmemiş PR, terk edilmiş iş veya hazır olmadığı belirtilen
  içerik varsa doğrudan merge için hazır sayma; PM'nin kapsam kararını iste.
- Uygun, açık PR'ı olmayan kişi dalını temiz entegrasyon dalında
  `git merge --no-ff` ile birleştir; bu akış için yeniden PR izni isteme.
  Sonucu test et ve yalnız doğrulanan birleşmeyi uzak `docs/weekly-pm-control`
  dalına açık hedef belirterek normal push et; bu aşamada `main`e push etme.
  Uzak hedef ilerlemişse fetch edip yeni baz üzerinde tekrar doğrula.
- Çatışmada yalnız bu akışın temiz worktree'sindeki aktif merge'i
  `git merge --abort` ile iptal et. Merge sonrası kontrol başarısızsa sonucu
  push etme; denemeyi ayrı dalda bırakıp doğrulanmış son entegrasyon SHA'sından temiz
  entegrasyon dalıyla devam et. Kullanıcı dosyalarını etkileme, ürün tercihi
  yaparak çatışma çözme. Dalı gerekçe, sahip ve sonraki adımla beklet.
- Kişi dallarını silme veya otomatik olarak `main`le yeniden yazma. Haftalık
  dal eşitlemesi üyenin sorumluluğudur; kontrol sonucunda eksikleri belirt.

## 4. Entegrasyon dalında kabul ve kanıt kontrolü

Entegrasyon bittiğinde fetch et; incelenen entegrasyon SHA'sını ve o sıradaki
uzak `main` SHA'sını ayrı kaydet. Kontrolleri entegrasyon commit'inde çalıştır.
Bekletilen dallar varsa rapor kapsamını açıkça sınırla. Mevcut CI dosyasındaki
komut ve sürümleri esas al; şu anki temel kontrol kümesi şöyledir:

- Backend, Python 3.12: `cd backend` ardından
  `python -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py -q`.
- Frontend: `cd frontend` ardından ayrı ayrı `pnpm test`, `pnpm lint`, `pnpm build`.
- Belge bağlantıları ve `git diff --check`; commit edilmiş farklar için de
  başlangıç `main` SHA'sı ile incelenen entegrasyon SHA'sı arasını kontrol et.

Daha geniş pytest/Behave, API/RBAC, AI/PDF veya performans kontrollerini haftanın
kabul ölçütü ya da kanıt boşluğu gerektiriyorsa çalıştır. Zaman aşımı kullan;
eksik araç, bağımlılık veya ortam durumunu `BLOCKED`/`TIMEOUT` olarak kaydet.
Komut, tarih, commit, ortam, gerçek sonuç ve sınırı raporla. Önceki CI sonucu
yerel yeniden çalıştırma değildir. Entegrasyonda regresyon çıkarsa sonucu
hazır gösterme; ilgili birleşimi ve düzeltme önerisini PM'ye sun.

Altı kişinin her haftalık hedefini şu zincirle değerlendir:

| Sahip / görev | Planlanan hedef | Gerçek çıktı | Kanıt ve commit | Kabul durumu | Eksik / blokaj | Sonraki adım |
|---|---|---|---|---|---|---|

- Kabul durumları: **tamamlandı, kısmi, blokeli, doğrulanamadı, başlanmadı**.
  Kanıt bulunamaması tek başına başlanmadı demek değildir.
- Dosya veya commit varlığı, merge ve yeşil CI tek başına kabul değildir.
  Entegrasyon dalına alınan iş ile `main`e teslim edilmiş işi ayır; `main`
  koşulu olan hedefi son birleşmeden önce tamamlandı sayma.
  Fixture/şema başarısı çalışan endpoint veya RBAC kanıtı değildir; frontend
  mock'u canlı entegrasyon değildir. Tasarım işi için test yerine gerekli
  insan incelemesi ve onay kanıtını değerlendir.
- Bilinen FAIL/PENDING/undefined step sayılarını koru; eksik endpointteki
  `404` yanıtını beklenen `401` başarısı sayma. Sahip beyanını bağımsız
  doğrulamadan ayrı etiketle. Erişilemeyen Project veya staging bilgisi yokluk kanıtı değildir.
- İnsan karar sınırı, aday AI görünürlüğü, RBAC, veri minimizasyonu ve audit
  gereksinimlerini ilgili işte kontrol et. Sır, tam bağlantı URI'si, gerçek CV,
  aday verisi veya ham sağlayıcı yanıtı rapora/issue'ya girmez. AI hiçbir
  `Offer` veya `Rejected` geçişini başlatamaz.

## 5. Kapanış, yeni plan ve backlog oluştur

PM olarak aşağıdaki belgeleri üret. Mevcut dosyayı keşfet; aynı hafta için
ikinci bir kanonik belge açma. Tekrar çalıştırmada tarihli yeni kanıt ekle,
önceki sonucu veya geçmiş raporları silerek değiştirme. Diğer üyelerin
kişisel planlarını/başarılarını onların adına yazma. Şablondan oluşturulan
belgelerde göreli bağlantıları hedef klasöre göre yeniden hesapla.

| Çıktı | Konum | Asgari içerik |
|---|---|---|
| Kapanan haftanın ekip raporu | `docs/reports/closure/WEEK_XX_CLOSURE_YYYY-MM-DD.md` | Dönem/baz SHA; altı kişi için hedef ve kanıt tablosu; merge/review kaydı; gerçek test sonuçları; kararlar, teslimler ve devreden işler |
| Gelecek haftanın PM ekip planı | `docs/reports/weekly_plan/WEEK_YY_PLAN.md` | Haftalık amaç; kişi bazlı çıktılar; öncelik ve iş sırası; bağımlılıklar, kritik yol ve teslim kapıları; backlog görev ID'leri |
| Gelecek haftanın backlog'u | `docs/reports/backlog/WEEK_YY_BACKLOG.md` | [Backlog şablonunun](docs/reports/WEEKLY_BACKLOG_TEMPLATE.md) doldurulmuş hali; kabul/test ayrıntıları, efor, devreden işler ve GitHub bağlantıları |

Bu belgeleri önce entegrasyon dalında hazırla. Başlangıç `main` SHA'sı,
incelenen entegrasyon SHA'sı ve **main'e aktarım bekliyor** durumunu belirt.
Son birleşme gerçekleştiğinde gerçek PR ve `main` kanıtını tarihli olarak ekle;
bu kanıt için gereken sonraki belge commit'ini de doğrula ve PR ile incelemeye
sun. Henüz gerçekleşmemiş merge SHA'sını belgeye önceden yazma.

Önce açık kararları, bekleyen review'ları ve bağımlılıkları açan işleri planla.
Personel planındaki sonraki hafta hedeflerini devreden işlerle birleştir;
tamamlanmış temeli yeniden görev diye yazma. Kişi başı 15–20 saat kapasiteyi
koru; test ve inceleme eforunu da hesaba kat. Sığmayan işleri gerekçeli erteleme
önerisi olarak göster. Her işe tek sorumlu, somut çıktı, ölçülebilir kabul,
bağımlılık, hedef tarih ve doğrulama ata. Eforların tahmin olduğunu belirt.

Mevcut sahiplik ve takvim içinde planı netleştir. Kapsam, sahiplik, kapasite
veya takvim değişikliği gerekiyorsa seçenek ve öneriyle PM'ye sor; gerekli
karar gelmeden öneriyi kesinleşmiş sayma. Ortak kararı ilgili sahiplerin
kanıtı olmadan kapatma. Onaylı kararların gereksinim/sözleşme/test hizalamasını
izle. [Karar kuyruğunu](docs/decisions.md) ve [belge indeksini](docs/README.md)
güncelle; plan hedefleri ile backlog ayrıntılarını ortak ID'lerle bağla.
Proje son haftasında takvim dışına yeni hafta uydurmak yerine kapanış ve açık
iş listesini hazırla.

## 6. Issue, Project ve reviewer takibi

- Önce mevcut issue/Project öğelerini bul. Özgün görev ID'sini, issue'yu ve
  devir geçmişini koru; tekrar çalıştırmada aynı işe yeni issue açma.
  Yeni işlerde mevcut numaralama düzenindeki kullanılmamış ID'yi seç.
- Kesinleşmiş backlog işleri için eksik issue'ları oluştur; mevcutların
  sahip, kabul, bağımlılık, hedef hafta, kanıt ve blokaj bilgilerini güncelle.
  Başkalarının yazdıklarını veya tarihsel kanıtlarını silme. Karar bekleyen
  öneriyi öneri olarak etiketle; taahhüt edilmiş görev gibi atama yapma.
- Project durumlarını `Backlog`, `Ready`, `In Progress`, `In Review`,
  `Blocked`, `Done` sözlüğüyle eşleştir. Yeni iş `Backlog` ile başlar;
  önkoşullar karşılanınca `Ready`, kabul kanıtı tamamlanınca `Done` olur.
  Issue'yu yalnız kabul ölçütleri karşılandığında kapat; merge tek başına yeterli değildir.
  `main` teslimi gereken iş entegrasyon dalında hazırsa `In Review` olarak
  kalsın; issue'yu son `main` birleşmesinden önce kapatma.
- Project yönetim sahibi Emirhan'dır; PM adına yapılan güncellemeleri URL ve
  tarihle kaydet. Alanları/iş akışını yeniden yapılandırma. Erişim yoksa
  yerel backlog'u tamamla; Project güncellendi deme, Emirhan için engeli ve
  aktarılacak değişiklikleri kaydet.
- Reviewer olarak yalnız Efe, Oğuzhan, Barkın, Kaan, Umut ve Emirhan içinden
  değişiklikten etkilenen, doğrulanmış hesaba sahip üyeleri seç. Mevcut review
  isteklerini tekrar gönderme. İsteği, review sonucunu ve ürün kabulünü ayrı tut.
- PM belgelerini entegrasyon dalında, yalnız bu akışa ait dosyaları içeren
  commit'lerle koru; son entegrasyon PR'ının kapsamına dahil et. Yetki veya
  hesap engelinde hazır yerel çıktıyı ve eksik handoff adımını belirt.

## 7. Son PM onayı ve main'e aktarım

1. `docs/weekly-pm-control` → `main` için mevcut açık entegrasyon PR'ını
   güncelle veya yoksa oluştur. Özgün kişi PR'larını, doğrudan alınan dalları,
   bekletilen işleri, haftalık belgeleri, test/CI kanıtını, risk ve geçiş
   etkisini açıklamaya ekle; ilgili ekip üyelerinden review iste.
2. PM'ye toplam diff'i, incelenen entegrasyon head'ini, hedef `main` SHA'sını
   ve kontrol sonuçlarını sun. **“Bu sonucu main'e al” anlamında açık son
   onay bekle.** Kişi PR'larına verilen onay bu toplu onayın yerine geçmez.
   Bu onay gelmeden `main`e push/merge etme veya auto-merge etkinleştirme.
3. Son merge öncesi hedef ve head'i yeniden doğrula. `main` ilerlemişse
   entegrasyon dalına al, kontrolleri yenile ve yeni head için son onayı al.
   Zorunlu CI ve insan review koşulları sağlanınca GitHub PR'ını merge commit
   ile birleştir. Entegrasyon dalını silme; otomatik dal silme ayarı bu dalı
   korumuyorsa silinmeden merge yöntemini sağla veya engeli PM'ye bildir.
4. Gerçek `main` merge SHA'sını ve o commit'e ait CI sonuçlarını doğrula;
   gerekirse temel kontrolleri o commit'te çalıştır. Regresyonda haftayı
   başarılı kapatma; düzeltme/geri alma önerisini PM'ye sun. Kanıtları tarihli
   kayda bağla; ancak bu aşamada `main` teslimi bekleyen issue/Project
   öğelerini diğer kabul koşulları da sağlanmışsa kapat.
5. Sonraki kontrolde aynı entegrasyon dalını koruyarak güncel `origin/main`i
   içine al; eski PR veya görevleri tekrar açma.

## Son kontrol ve kullanıcıya teslim

Yeni/değişen belgelerin göreli bağlantılarını ve `git diff --check` sonucunu
kontrol et. Aynı görevin plan, backlog, issue ve Project durumlarının uyumunu
doğrula; gerçekleşmeyen işlemi başarı sayma. Uzak işlemleri sonuçtan sonra
yeniden okuyarak doğrula ve ilgili bağlantıları yerel kayda ekle.

Kullanıcıya kısa olarak entegrasyon SHA'sını, `main` SHA'sını, main'e aktarımın
beklediğini veya gerçekleştiğini, birleşen/bekleyen işleri, altı
kişinin kabul durumunu, önemli test sonuçlarını, gelecek haftanın önceliklerini,
üretilen dosyaları, issue/review güncellemelerini ve kalan PM kararlarını sun.
Güvenli ve bağımsız işleri tamamlamadan yalnız plan önerisiyle durma; izin veya
karar gerektiğinde nedenini ve engellenen somut işlemi açıkça belirt.
