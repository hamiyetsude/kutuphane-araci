# Kütüphane Yönetim Aracı

Üye, kitap ve ödünç kayıtlarını CSV'den okuyan; gecikmeleri ve TL cezasını hesaplayan; menüden ve komut satırından kullanılabilen, metin + JSON rapor üreten bir Python konsol uygulaması.

## Kurulum ve çalıştırma

Gereksinim: Python 3.10 veya üstü. Komutlar proje klasörünün içinde çalıştırılır.

```bash
git clone https://github.com/hamiyetsude/kutuphane-araci.git
cd kutuphane-araci
python -m pip install -r requirements.txt   # sadece pytest

python -m kutuphane                  # menülü mod
python -m kutuphane --gecikenler     # geciken kitaplar
python -m kutuphane --ceza U01       # üyenin toplam cezası
python -m kutuphane --json rapor.json
python -m kutuphane --ara ali        # SERBEST EK: kitap adı/yazar araması
python -m pytest -q                  # testler
```

Ek seçenekler: `--bugun 2026-12-04` (hesap tarihini sabitler), `--veri KLASOR` (başka CSV klasörü), `--ayrinti` (atlanan bozuk satırları tek tek gösterir).

## Örnek çıktı

Örnek veri Aralık 2026'ya göre hazırlandı. Farklı bir günde de aynı sonuçları görmek için `--bugun 2026-12-04` verilebilir:

```text
> python -m kutuphane --gecikenler --bugun 2026-12-04
Uyarı: 8 bozuk satır atlandı. (Ayrıntı için --ayrinti)
Geciken kitaplar (2026-12-04, limit 14 gün):
Üye                   Kitap                       Alış         Gecikme        Ceza
----------------------------------------------------------------------------------
Elif Şahin            Saatleri Ayarlama Enstitüsü 2026-10-15     36 gün    90,00 TL
Ayşe Yılmaz           Suç ve Ceza                 2026-11-01     19 gün    47,50 TL
Zeynep Demir          Tutunamayanlar              2026-11-10     10 gün    25,00 TL

> python -m kutuphane --ceza U01 --bugun 2026-12-04
Üye: U01 - Ayşe Yılmaz  (2026-12-04)
  Suç ve Ceza                  alış: 2026-11-01  (elinde)  gecikme: 19 gün  ceza: 47,50 TL
  İnce Memed                   alış: 2026-11-25  (elinde)  gecikme: 0 gün  ceza: 0,00 TL
  TOPLAM CEZA: 47,50 TL
```

## Kural

```
gecikme_gunu = max(0, (bugun - alis_gunu) - 14)
ceza         = gecikme_gunu * 2.50 TL     (Decimal, 2 ondalık)
```

İade edilmiş kitapta `bugun` yerine **iade tarihi** kullanılır; yani geç iade edilen kitabın cezası da üyenin toplamına girer. "Gecikenler" listesi ise sadece **hâlâ iade edilmemiş** kitapları gösterir.

## Proje yapısı (katmanlar)

```
kutuphane/
  model.py     Uye, Kitap, Odunc sınıfları + metotları            (Hafta 3)
  cekirdek.py  SAF fonksiyonlar: gecikme, ceza, arama              (iş mantığı)
  veri.py      CSV okuma, bozuk satır temizleme, JSON yazma        (Hafta 5, 8)
  rapor.py     Metin ve JSON'a uygun sözlük üretir (ekrana basmaz)
  menu.py      Menülü döngü: seç → işlem → tekrar                 (Hafta 1–2)
  cli.py       argparse ile komutlar, hata yakalama                (Hafta 5)
  __main__.py  python -m kutuphane giriş noktası
veri/          örnek CSV'ler (bilerek bozuk satırlar içerir)
tests/
  test_cekirdek.py  gecikme, ceza, gecikenler, toplam ceza, arama   (Hafta 6)
  test_veri.py      bozuk satır, eksik dosya, yanlış başlık, tarih
  test_cli.py       --json, --ceza, hata kodları, menü döngüsü
```

## Haftalar → projedeki karşılığı

| Hafta | Konu | Nerede? |
|---|---|---|
| 1–2 | koşul, döngü, girdi | `menu.py` → `menu_calistir`: `while True` döngüsü, `input` ile seçim, `if/elif` ile işlem |
| 3 | sınıflar | `model.py` → `Uye.__str__`, `Kitap.eslesir_mi`, `Odunc.gecikme_gunu/ceza/iade_edildi` |
| 4 | modüller | `kutuphane` paketi: model / cekirdek / veri / rapor / menu / cli |
| 5 | dosya, istisna, CLI | `veri.py` CSV okuma + `VeriHatasi`; `cli.py` argparse |
| 6 | kalite | tüm imzalarda tip ipucu, her modül/fonksiyonda docstring; `tests/` içinde 30 test (`parametrize` + `raises`) |
| 7 | proje / Git | [GitHub reposu](https://github.com/hamiyetsude/kutuphane-araci), `.gitignore`, anlamlı commit geçmişi |
| 8 | veri katmanı | bozuk satır atlanır ve sayısı bildirilir; para `Decimal`; `--json` |

## Hata davranışı

- Dosya yoksa ya da başlık yanlışsa program çökmez: `HATA: ...` yazar, çıkış kodu 1 olur.
- Bozuk satırlar (boş alan, hatalı tarih, iade < alış, gelecekteki alış tarihi, bilinmeyen üye/kitap, tekrarlı no) **atlanır**; kaç tane atlandığı ekrana, listesi JSON raporuna yazılır. Örnek veride bilerek 8 bozuk satır vardır.

## Serbest ek özellik

**Kitap arama (`--ara` ve menü 3):** kitap adında veya yazarında geçen metne göre büyük/küçük harfe duyarsız arama yapar; Türkçe `I/ı`, `İ/i` harflerini doğru eşleştirir (`TANPINAR` → `Tanpınar`). Testi: `tests/test_cekirdek.py::test_kitap_ara`.

---

## Tasarım Günlüğü / Savunma

**1. Neden bu katmanlara böldüm?**
Her dosyanın tek bir işi var. Gecikme ve ceza hesabı `cekirdek.py` içinde saf fonksiyon: dosya okumuyor, ekrana yazmıyor, sadece tarih/sayı alıp sonuç döndürüyor. Bu sayede testlerde CSV dosyası hazırlamadan doğrudan `gecikme_gunu(alis, bugun)` çağırıp sonucu kontrol edebiliyorum. Dosya işleri `veri.py`'de, metin üretme `rapor.py`'de, ekrana basma ise sadece `menu.py` ve `cli.py`'de. Böylece örneğin menüyü değiştirsem hesaplama bozulmuyor.

**2. Neden para için `Decimal`?**
`float` sayıları ikilik sistemde tutar ve bazı ondalıkları tam gösteremez: `0.1 + 0.2` sonucu `0.30000000000000004` çıkar. Parada bu küçük hatalar toplandıkça yanlış tutar demek. `Decimal("2.50")` ondalığı tam tutar; `quantize(Decimal("0.01"))` ile sonucu her zaman 2 basamağa (kuruşa) yuvarlıyorum. JSON'a da parayı sayı olarak değil `"47.50"` metni olarak yazıyorum ki okuyan program yine float'a çevirip hassasiyeti kaybetmesin.

**3. Bozuk satırları neden atlıyorum da programı durdurmuyorum?**
İki farklı durum var. Dosya yoksa ya da başlık yanlışsa hiçbir satıra güvenemem; bu yüzden `VeriHatasi` fırlatıp anlamlı bir mesajla çıkıyorum (çökme yok, çıkış kodu 1). Ama 100 satırlık dosyada tek bir satırın tarihi hatalıysa, geri kalan 99 doğru kaydı da çöpe atmak mantıklı değil. O satırı atlıyorum, nedenini listeye ekliyorum ve kullanıcıya "8 bozuk satır atlandı" diyorum. Ayrıntısı `--ayrinti` ile ekranda, ayrıca JSON raporunda görülüyor.

**4. Zorlandığım yer ve nasıl çözdüm:**
`model.py` içindeki `Odunc` sınıfı `cekirdek.py`'deki hesap fonksiyonlarını kullanıyor; `cekirdek.py`'deki `gecikenler()` ise tip ipucu için `Odunc` sınıfını istiyor. İki dosya birbirini import edince döngüsel import hatası oluşuyor. Bunu `from __future__ import annotations` ve `if TYPE_CHECKING:` bloğuyla çözdüm: `Odunc` sadece tip denetimi sırasında import ediliyor, program çalışırken edilmiyor.
Bir de iade edilmiş kitaplarda gecikmenin nasıl hesaplanacağına karar vermem gerekti: iade edilen kitapta "bugün" yerine iade tarihini kullanıyorum; böylece geç iade edilen kitabın cezası da üyenin toplamına giriyor ama "gecikenler" listesinde görünmüyor.

### Yapay zekâ kullanımı

- **Nerede yardım aldım:** Projenin tamamını bir yapay zekâ kod asistanıyla (Antigravity) birlikte oluşturdum: proje föyünü verip katmanlı yapıyı, sınıfları, CSV okuma kodunu, testleri ve örnek veriyi ürettirdim; GitHub reposunun açılması ve commit'ler de asistan aracılığıyla yapıldı. Kodu teslimden önce dosya dosya okuyup her parçanın ne yaptığını anlamaya çalıştım.
- **YZ'nin önerip DEĞİŞTİRİLEN / REDDEDİLEN kararlar ve nedenleri:**
  - İlk sürümde atlanan bozuk satırların tamamı her komutta uzun uzun ekrana basılıyordu. Bu, asıl çıktıyı (geciken listesi) gölgeliyordu. Bunu değiştirip varsayılan olarak sadece sayıyı gösterdim, tam listeyi `--ayrinti` seçeneğine ve JSON raporuna taşıdım.
  - `OkumaSonucu` sınıfı ilk başta sadece Python 3.12+'da çalışan `class OkumaSonucu[T]` sözdizimiyle yazılmıştı. Okuldaki bilgisayarlarda daha eski Python olabileceği için bunu reddedip `Generic[T]` ve `TypeVar` kullanan, eski sürümlerde de çalışan yazıma geçtim.
  - Hatalı tarihte Python'un İngilizce mesajı (`month must be in 1..12`) görünüyordu; `tarih_coz` fonksiyonunda hatayı yakalayıp Türkçe ve anlaşılır bir mesaja (`hatalı tarih '2026-13-01' (YYYY-AA-GG olmalı)`) çevirdim.
- **Kod nasıl doğrulandı:** `python -m pytest -q` ile 30 testin hepsi yeşil geçiyor; ayrıca `pyflakes` ile kullanılmayan import / ölü kod olmadığı kontrol edildi. Örnek veri elle de hesaplandı: U01, K01'i 2026-11-01'de almış; 2026-12-04'te 33 gün geçmiş, 33 − 14 = 19 gün gecikme, 19 × 2,50 = 47,50 TL — program da aynı sonucu veriyor. Tüm komutlar (`--gecikenler`, `--ceza U01`, `--json`, `--ara`, menü) tek tek çalıştırılıp denendi.
