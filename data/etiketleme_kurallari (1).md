# Etiketleme Kuralları (Ground Truth)

**Sahipleri:** Kişi 5 (Data Engineer) ve Kişi 6 (Evaluation Engineer)
**Sürüm:** v1.2, 28.11.2026

**Değişiklikler (v1.1 → v1.2):**
- 1.1 company: SROIE için not eklendi (tescilli unvan adresin altında basılı olabilir; SROIE etiketleri bazen unvan, bazen marka/şube adıdır).
- 2 karşılaştırma: company için "içinde geçme" kuralı eklendi (ölçümden önce, 28.11.2026).

**Önceki değişiklikler (v1 → v1.1):**
- 1.4 total: negatif toplam kuralı eklendi (iade/düzeltme faturaları, örn. SROIE X51006556654 `-6.42`, X51006556723 `-5.09`).
- 1.5: etiketlerin nasıl kontrol edildiği eklendi.
- 3: SROIE etiket hatalarının `corrections.json` ile düzeltilmesi eklendi (X00016469670: `B1750` → `81750`).

Bu kurallar **bütün fişlere aynı şekilde** uygulanır: SROIE fişleri ve Türkçe fişlerin hepsi. Kural değişirse sürüm numarası artırılır ve tüm etiketler yeniden kontrol edilir.

---

## 1. Alanlar

Her fiş için 4 alan çıkarılır: `company`, `address`, `date`, `total`.

### 1.1 company (işletme adı)

- **Kural:** Fişin üstünde, adres başlamadan önce basılı olan işletme adı satırları alınır ve tek satırda birleştirilir. Yazım fişte basıldığı gibi korunur.
- **Alınmayan satırlar:**
  - Kişi adı satırları, örneğin şahıs işletmesinin sahibi ("HASAN NURİ MAZICI", "ECZ. HASAN AKMAN").
  - Şube/mağaza adı satırları, örneğin "KAGITHANE REZIDANSE M MIGROS" veya "Pandora FORUM ISTANBUL".
  - Grafik logolar. Sadece basılı yazı esas alınır.
- **company_aliases (kabul edilen alternatifler):** Bloğun ilk satırı ayrı bir marka/tabela adıysa, bu ad alternatif olarak eklenir. Örneğin "STARBUCKS COFFEE" ile "SHAYA KAHVE SAN VE TİC. A.Ş." birlikte basılmışsa. Model `company` değerini **ya da** alternatiflerden birini bulursa doğru sayılır.

| Fiş | company | company_aliases |
|---|---|---|
| Coffee Nuri | `COFFEE NURİ` | – (sahibinin adı alınmaz) |
| Arel (2 satıra bölünmüş) | `AREL GRUP KAFE RESTORAN VE REKLAM TİCARET LTD ŞTİ` | – |
| Starbucks | `STARBUCKS COFFEE SHAYA KAHVE SAN VE TİC. A.Ş.` | `STARBUCKS COFFEE` |

- **SROIE notu:** Yukarıdaki kural Türkçe fişlerin etiketleri için yazıldı. SROIE'nin company etiketleri veri setinin kendi etiketleridir ve değiştirilmez. Bu etiketler tutarlı değil: bazı fişlerde tescilli unvan (`DEWINA HOST SDN BHD`), bazılarında marka adı (`SECRET RECIPE RESTAURANT`), bazılarında marka ve şube adı (`BHPETROL PERMAS JAYA 2`) yazılmış. SROIE fişlerinde tescilli unvan (SDN BHD, BHD, S/B gibi) **adresin altında da** basılı olabilir.
- Bu yüzden model, tescilli unvanı fişin herhangi bir yerinden alabilir ve marka adıyla birlikte yazabilir. Bu fark etiketler değiştirilerek değil, karşılaştırma kuralıyla (bölüm 2, "içinde geçme") karşılanır.

### 1.2 address (adres)

- **Kural:** Fişin üstündeki adres bloğu alınır: mahalleden il/ilçeye kadar, tek satırda birleştirilir. Yazım fişte basıldığı gibi korunur. Yazım hatası varsa o da korunur (örneğin "ATEŞEHİR").
- **Dahil değil:** vergi dairesi ve numarası (V.D./VKN), telefon, e-posta, web adresi, MERSİS, ticaret sicil no, adresin başındaki mağaza kodu (örneğin "7102-", "13413").
- **İki adres varsa:** "MERKEZ ADRESİ" gibi açıkça etiketlenmiş ikinci adres alınmaz. Müşteri adresi de alınmaz (SROIE'deki Gardenia fişi gibi).
- **Dış bilgi kullanılmaz.** "Bu aslında genel merkez adresi" gibi fişte yazmayan bir bilgiye göre seçim yapılmaz.

### 1.3 date (tarih)

- **Format:** `YYYY-AA-GG`, örneğin `2026-11-23`. Fişteki her yazım bu formata çevrilir: `23/11/2026`, `23.11.2026`, `23-11-2026`, `06/11/26`, `14/JUN/2017`.
- Fişte **insanın okuyabildiği** tarih yazılır. Bir hane kısmen silik ama okunabiliyorsa yazılır.
- Tarih **hiç okunamıyorsa** değer `null` olur ve `notes` alanına "tarih okunaksız" yazılır. Tahmin edilmez.
- Birden fazla tarih varsa (örneğin satış tarihi ve banka slibi tarihi), işlem/satış tarihi alınır. Bunlar genelde aynıdır.

### 1.4 total (toplam)

- **Kural:** Müşterinin **ödediği tutar**. KDV dahil, indirimler düşülmüş tutar, yani "TOPLAM" ya da "Ödenecek Tutar" satırı.
- **Alınmayan tutarlar:** verilen nakit, para üstü, KDV hariç ara toplam ("Mal Hizmet Toplam Tutarı"), KDV tutarı (TOPKDV).
- **Format:** Nokta ondalıklı, binlik ayraç yok, 2 basamak: `1600.17`, `3249.00`, `8.70`.
  - `*1.600,17` → `1600.17`
  - `TRY3.249,00` → `3249.00`
  - `1,637.95` → `1637.95`
- **Negatif toplam:** İade ya da düzeltme faturalarında toplam eksi olabilir. Fişte öyle basılıysa eksi işaretiyle yazılır, örneğin `-6.42`.

---

### 1.5 Etiketlerin kontrolü

- Türkçe fişlerin etiket taslakları yapay zeka (Claude) yardımıyla hazırlandı. Kişi 5 her etiketi fotoğrafıyla karşılaştırarak kontrol etti (27.11.2026).
- SROIE etiketleri veri setinin kendi etiketleridir. Kod tarafından ortak formata çevrildi, şüpheli satırlar (`data/sroie/issues.csv`) elle kontrol edildi.
- Raporda ve yapay zeka kullanım beyanında bu süreç olduğu gibi yazılır.

## 2. Karşılaştırma (Kişi 6'nın değerlendirme kodu)

Model çıktısı ile doğru cevap karşılaştırılmadan önce **ikisi de normalize edilir:**

1. Büyük harfe çevrilir. Türkçe karakterler sadeleştirilir: İ→I, Ş→S, Ğ→G, Ü→U, Ö→O, Ç→C, ı→I.
2. Noktalama işaretleri kaldırılır, birden fazla boşluk teke indirilir.

| Alan | Doğru sayılma şartı |
|---|---|
| `date` | Normalize edilmiş değer **birebir** aynı |
| `total` | Sayı olarak aynı (`1600.17 == 1600.170`) |
| `company` | `company` ya da `company_aliases` içindeki değerlerden biriyle benzerlik **≥ 0.90**, **ya da** bu değerlerden biri tahminin içinde tam kelimeler olarak geçiyor (aşağıya bakın) |
| `address` | `address` ile benzerlik **≥ 0.90** |

Benzerlik: karakter düzeyinde oran, Python `difflib.SequenceMatcher(None, a, b).ratio()`. Eşik (0.90) **ölçümden önce** sabitlenir ve sonra değiştirilmez.

**company için "içinde geçme" kuralı (v1.2):** Normalize edilmiş doğru cevap (ya da bir alias), normalize edilmiş tahminin içinde **tam kelimeler olarak** geçiyorsa company doğru sayılır. Kelimenin bir parçası sayılmaz: `AEON` doğru cevabı `AEONIX` içinde geçmiş sayılmaz.

Neden: Prompt marka adıyla tescilli unvanı birlikte yazdırıyor, SROIE etiketinde ise çoğu zaman bunlardan sadece biri var. Doğru firma bulunduğu halde benzerlik eşiğin altında kalıyor (28.11.2026'da ölçüldü):

| Doğru cevap (SROIE) | Tahmin | Benzerlik | v1.2 kuralıyla |
|---|---|---|---|
| `SECRET RECIPE RESTAURANT` | `SECRET RECIPE RESTAURANT SECRET RECIPE MANUFACTURING SDN BHD` | 0.57 | doğru |
| `DEWINA HOST SDN BHD` | `BURGER KING DEWINA HOST SDN BHD` | 0.76 | doğru |
| `BHPETROL PERMAS JAYA 2` | `BHPETROL PERMAS JAYA 2 BHP PETROL SDN BHD` | 0.70 | doğru |

Bu kural ölçüm yapılmadan önce eklendi. Ölçümden sonra değiştirilmez.

---

## 3. Hazır veri setindeki etiket hataları (SROIE)

- SROIE'nin kendi etiketlerinde de hatalar olabilir. Örneğin X00016469670 fişinde fişte `81750` yazıyor, etikette `B1750` yazılmış.
- Böyle bir hata görülürse etiket **elle değiştirilmez.** Düzeltme, gerekçesiyle birlikte `data/sroie/corrections.json` dosyasına yazılır ve kod tarafından uygulanır. Böylece hangi etiketin neden değiştiği her zaman görülebilir.
- Düzeltme **sadece fişte açıkça okunan** bilgiye göre yapılır. Model çıktısına bakarak düzeltme yapılmaz.

## 4. Kişisel veri

- Kart numaraları (maskeli olanlar dahil) siyah kutuyla kapatılır.
- Müşteri adı, telefon, e-posta, TC kimlik no (gerçekse) ve sadakat kart numarası olan fişler kapatılır ya da setten çıkarılır.
  - **TR013** (MediaMarkt) müşteri firma bilgisi nedeniyle setten çıkarıldı.
  - Sephora değişim belgesi toplam tutar içermediği ve müşteri bilgisi olduğu için alınmadı.
  - A101 fişi okunaksız olduğu için çıkarıldı.
- Şahıs işletmelerinde sahip adı fotoğrafta kalabilir, çünkü yasal unvanın parçasıdır. Ama **etikete yazılmaz** (bkz. 1.1).
- Fotoğrafların metadata'sı (EXIF: konum, cihaz) silinmiştir.

---

## 5. Geliştirme / test ayrımı

- **SROIE:** Geliştirme örnekleri (`data/samples/`) sadece SROIE **train** setinden alınır. Ölçüm SROIE **test** setinde (347 fiş) yapılır. Bütün yöntemlerin koşacağı sabit alt küme: rastgele 100 fiş (seed = 42, `labels.jsonl` içindeki `subset100` alanı).
- **Türkçe fişler (22):** 5 fiş `dev`, 17 fiş `test`. Seçim rastgele yapılır (seed = 42). Ayrım `labels.jsonl` dosyasındaki `split` alanında yazılıdır.
- **Prompt ve kod ayarları sadece `dev` fişleriyle yapılır.** `test` fişleri yalnızca final ölçümde kullanılır.
- Türkçe test seti küçüktür (17 fiş). Raporda ana sonuçlar SROIE testinden verilir. Türkçe sonuçlar "ek gözlem" olarak, ham sayıyla birlikte yazılır (örneğin "17 fişin 14'ü").
