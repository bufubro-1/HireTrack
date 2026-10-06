# HireTrack — Use Case Tanımları

**Sürüm:** 1.0  
**Durum:** Gereksinim tabanı  
**Üst seviye kaynak:** [Requirements Definition Report](../REQUIREMENTS.md)

Bu use case'lerde AI çıktısı yalnızca danışmanlık niteliğindedir. Adayı işe alma,
reddetme veya teklif verme kararı yetkili bir insanın açık eylemi olmadan
oluşamaz.

## UC-01 — İş ilanı oluşturma ve yayınlama

| Alan | Tanım |
|---|---|
| Birincil aktör | Recruiter |
| Amaç | Doğrulanmış nitelikleri olan bir iş ilanı oluşturup yayımlamak |
| İlgili gereksinimler | FR-01, FR-02, FR-16, FR-18 |
| Ön koşullar | Aktör oturum açmıştır ve `recruiter` rolüne sahiptir. |
| Tetikleyici | Recruiter yeni ilan açmayı seçer. |

**Ana akış:** (1) Recruiter başlık, açıklama, konum, istihdam bilgisi ve
gerekli/tercih edilen nitelikleri gönderir. (2) Sistem alanları doğrular ve
ilanı taslak olarak kaydeder. (3) Recruiter ilanı yayımlar. (4) Sistem ilanı
public listede görünür kılar ve audit kaydı oluşturur.

**Alternatif akışlar:** Zorunlu alan eksik/geçersizse sistem `422` döner. Kimliği
doğrulanmamış istek `401`, rolü yetersiz kullanıcı `403` alır.

**Kabul ölçütleri:** Yayımlanmış ilan `GET /v1/requisitions?status=published`
sonucunda döner; nitelikler korunur ve oluşturma/yayınlama eylemleri audit edilir.

## UC-02 — Aday başvurusu ve PDF özgeçmiş kabulü

| Alan | Tanım |
|---|---|
| Birincil aktör | Candidate |
| Amaç | Yayımlanmış bir ilana başvurmak ve geçerli PDF özgeçmiş yüklemek |
| İlgili gereksinimler | FR-03, FR-04, FR-05, FR-18 |
| Ön koşullar | Hedef ilan yayımlanmıştır. |
| Tetikleyici | Candidate başvuru formunu gönderir. |

**Ana akış:** (1) Candidate iletişim bilgilerini ve ilan kimliğini gönderir.
(2) Sistem başvuruyu `Applied` durumunda oluşturur. (3) Candidate PDF yükler.
(4) Sistem MIME türünü ve boyutu doğrular, dosyayı güvenli depoya bağlar ve
işleme kaydı/audit olayı oluşturur.

**Alternatif akışlar:** Yayımlanmamış ilan için başvuru `422`; PDF olmayan veya
limit üstü dosya `422` ile açık mesaj döner. Metin çıkarımı başarısız olsa da
başvuru korunur ve görünür bir anomali kaydedilir.

**Kabul ölçütleri:** Başvuru `Applied` başlar; yalnız kabul edilmiş PDF dosyası
ilişkilendirilir; işlem hatası aday başvurusunu silmez.

## UC-03 — AI destekli değerlendirmeyi görüntüleme

| Alan | Tanım |
|---|---|
| Birincil aktör | Recruiter |
| Amaç | Adayın iş nitelikleriyle karşılaştırılmış advisory değerlendirmesini ve belirsizliklerini incelemek |
| İlgili gereksinimler | FR-06, FR-07, FR-08, FR-18, NFR-06 |
| Ön koşullar | Başvuru ve resume işleme kaydı vardır; aktör recruiter'dır. |
| Tetikleyici | Recruiter aday detayında değerlendirmeyi açar. |

**Ana akış:** (1) Sistem yapılandırılmış profil, nitelik uyumu, boşluklar,
model/işleme metadatası ve belirsizlik/anonmali bilgisini döner. (2) Arayüz/API
sonucu `AI-assisted — advisory only` olarak işaretler. (3) Sistem değerlendirme
görüntülemesini audit eder.

**Alternatif akışlar:** İşleme tamamlanmadıysa `pending`, hata varsa `failed`
durumu ve anomali gösterilir. AI yanıtı hiçbir pipeline geçişi başlatmaz.

**Kabul ölçütleri:** Sonuçta advisory etiketi, uygulama ve ilan bağlantısı,
nitelik boşlukları ve belirsizlik bilgisi bulunur; ham prompt/token saklanmaz.

## UC-04 — İnsan kontrollü pipeline geçişi

| Alan | Tanım |
|---|---|
| Birincil aktör | Recruiter veya Hiring Manager |
| Amaç | Başvuruyu izin verilen bir sonraki duruma taşımak |
| İlgili gereksinimler | FR-09, FR-10, FR-11, FR-15, FR-18 |
| Ön koşullar | Aktör kimliği doğrulanmıştır; başvuru mevcuttur. |
| Tetikleyici | Aktör pipeline durumunu değiştirmeyi seçer. |

**Ana akış:** (1) Yetkili insan aktör hedef durumu ve isteğe bağlı gerekçeyi
gönderir. (2) Sistem geçişi workflow tablosuna ve role göre doğrular. (3)
Sistem durum, aktör, zaman ve gerekçeyi audit eder. (4) Uygun olduğunda aday
bildirim olayı oluşturur.

**Alternatif akışlar:** Kural dışı durum geçişi `422`; rolü yetersiz aktör
`403`; AI servis kimliği `Offer` veya `Rejected` geçişi başlatmaya çalışırsa
`403` alır.

**Kabul ölçütleri:** `Offer` ve `Rejected` yalnız yetkili insan tarafından
yapılır; her geçiş izlenebilir; bildirim AI iç gerekçelerini içermez.

## UC-05 — Görüşmeci atama ve scorecard gönderme

| Alan | Tanım |
|---|---|
| Birincil aktör | Recruiter (atama), Interviewer (scorecard) |
| Amaç | Teknik görüşme için görüşmeci atamak ve yapılandırılmış geribildirim toplamak |
| İlgili gereksinimler | FR-12, FR-13, FR-14, FR-16, FR-18 |
| Ön koşullar | Başvuru `Technical Interview` durumundadır. |
| Tetikleyici | Recruiter görüşmeci atar veya atanmış görüşmeci scorecard açar. |

**Ana akış:** (1) Recruiter bir veya daha fazla görüşmeci atar. (2) Atanmış
interviewer puanları ve yazılı geribildirimi gönderir. (3) Sistem alanları
doğrular, gönderimi görüşmeci ve başvuruyla bağlar, audit eder. (4) Recruiter
veya hiring manager scorecard'ı inceler.

**Alternatif akışlar:** Atanmamış görüşmeciye erişim/gönderim `403`; puan veya
zorunlu geribildirim eksikse `422` döner.

**Kabul ölçütleri:** Yalnız atanmış interviewer scorecard oluşturur; inceleme
ekranı görüşmeci, zaman, puan ve geribildirimi gösterir.

## UC-06 — Yetkili kullanıcının başvuruları filtrelemesi

| Alan | Tanım |
|---|---|
| Birincil aktör | Recruiter veya Hiring Manager |
| Amaç | Yetki kapsamındaki başvuruları ilan ve pipeline durumuna göre bulmak |
| İlgili gereksinimler | FR-11, FR-16, NFR-02, NFR-04 |
| Ön koşullar | Aktör geçerli JWT ile oturum açmıştır. |
| Tetikleyici | Aktör aday panosunda filtre uygular. |

**Ana akış:** (1) Aktör ilan kimliği ve/veya durum filtresi gönderir. (2)
Sistem yetki kapsamını uygular. (3) Sistem filtrelerle uyumlu başvuruları ve
uygulanan filtre bilgisini döner.

**Alternatif akışlar:** Kimlik bilgisi yok/geçersizse `401`; erişim kapsamı
dışındaki veri isteği `403` veya boş yetkili sonuç döner; geçersiz filtre
değeri `422` döner.

**Kabul ölçütleri:** Recruiter kendi yetkili kapsamındaki filtrelenmiş sonucu
alır; adayın özel verisi yetkisiz kullanıcıya sızmaz.

## İzlenebilirlik özeti

| Use case | Kabul testi |
|---|---|
| UC-01 | `backend/tests/requirements/test_uc01_requisitions.py` |
| UC-02 | `backend/tests/requirements/test_uc02_applications.py` |
| UC-03 | `backend/tests/requirements/test_uc03_assessments.py` |
| UC-04 | `backend/tests/requirements/test_uc04_pipeline.py` |
| UC-05 | `backend/tests/requirements/test_uc05_scorecards.py` |
| UC-06 | `backend/tests/requirements/test_uc06_application_filters.py` |
