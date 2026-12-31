# Kryptos K4 — çalışma özeti

## Durum

K4, 97 harften oluşan son bölüm. Kamuya açık kriptanalitik çözüm yok. İki plaintext parçası doğrulanmış crib olarak kullanılabilir:

| Konumlar (1-tabanlı) | Plaintext | Ciphertext |
|---|---|---|
| 22–34 | `EASTNORTHEAST` | `FLRVQQPRNGKSS` |
| 64–74 | `BERLINCLOCK` | `NYPVTTMZFPK` |

Bu 24 harf, geri kalan metni tahmin etmek için değil, yöntemleri falsifiye etmek için kullanılmalı.

## Crib’lerin mantığı ve güven düzeyi

### `EASTNORTHEAST`

`EAST` parçası 2020’de Sanborn tarafından 22–25. pozisyonlar için doğrulandı. `NORTHEAST` daha önce verilmişti; birlikte 22–34 aralığında `EASTNORTHEAST` olarak sabitlendi. Bu ifade, Kryptos heykelinin yakınındaki pusula/taş düzeninde görülen yönle ilişkili bir sanatçı ipucudur. Dolayısıyla yalnızca İngilizce bir kelime tahmini değil, fiziksel esere bağlı bir crib’dir.

### `BERLINCLOCK`

Sanborn 2010’da 64–69. pozisyonlardaki ciphertext’i `BERLIN` olarak açıkladı; daha sonra `CLOCK` ile birlikte 64–74 aralığı sabitlendi. Buradaki referans Berlin Alexanderplatz’daki World Clock’tur. Berlin Duvarı’nın yıkılışı ve Berlin World Clock bağlantısı, kelimenin rastgele seçilmediğini gösterir.

### Bu bize ne söyler, ne söylemez?

- Aynı harfin farklı konumlarda farklı ciphertext harflerine dönüşmesi, basit monoalfabetik substitution’ı zayıflatır.
- İki crib’in farklı temalara ait olması, bunların doğrudan anahtar kelime olduklarını kanıtlamaz; sanatçı bunları özellikle doğrulama noktaları olarak seçmiş olabilir.
- “Doğrudan pozisyon eşleşmesi” ifadesi transposition’ı zayıflatır ama Sanborn’un açıklamalarını tüm ara katmanların matematiksel tanımı gibi almamalıyız.
- Crib’lerden key-stream çıkarmak ancak seçilen alfabe ve cipher ailesi önceden tanımlıysa anlamlıdır; aksi halde 24 nokta ile sonsuz sayıda yapay kural uydurulabilir.

Bu nedenle her yeni deneyde `EASTNORTHEAST` ve `BERLINCLOCK` önce sabit veri, sonra da ayrı ayrı eğitim/holdout blokları olarak kullanılacak.

## En önemli sonuçlar

- Standart/anahtarlı Vigenère, Beaufort, Quagmire, autokey, running-key, Gromark, Hill ve çok sayıda anahtar türevi kapsamlı biçimde test edilmiş; anlamlı tam eşleşme bulunmamış.
- Basit columnar/route transposition ve K3-benzeri grid rotaları da mevcut kapsamlarında elenmiş.
- K4 ciphertext istatistikleri çoğunlukla rastgele görünüyor.
- En ilginç kalan yapısal iz, 7/21 ritmi ve width-21 tekrarları; ancak düzeltilmiş anlamlılık zayıflıyor ve tek başına yöntem kanıtlamıyor.
- Sanborn’un “one-to-one”, “change the language base” ve “more than one stage” ifadeleri, plaintext öncesi masking/alphabet dönüşümü gibi hipotezleri açık bırakıyor.

## Çözüm standardı

Bir aday ancak şu altı koşulu birlikte sağlarsa ciddiye alınacak:

1. 97 harfin tamamını tutarlı plaintext olarak üretmeli.
2. 24 public crib’i doğru konumlarda eşleştirmeli.
3. Yerel düzeltme, seçmeli harf veya sonradan eklenen istisna kullanmamalı.
4. Anahtar, alfabe, offset, padding ve tüm parametreleri açık olmalı.
5. Bağımsız bir kodla ve K1–K3 bilinen-cevap kontrolleriyle doğrulanmalı.
6. Rastgele/shuffled kontrol karşısında anlamlı üstünlük göstermeli.

## Bundan sonra test edilecek alanlar

1. Public crib’lerden türeyen implied-keystream’i farklı alfabe/masking modellerinde karşılaştırmak.
2. 7/21 yapısını, önceden tanımlı ve küçük bir model ailesinde kontrol etmek; post-hoc desen avcılığı yapmamak.
3. İki aşamalı ama açıkça tanımlı substitution/masking modellerini K1–K3 üzerinde eğitip K4’te holdout crib ile denemek.
4. Her deneyi JSON/CSV loglamak: hipotez, parametre, kod sürümü, süre, skor, sonuç, neden elendi.

## Kaynak klasörleri

- `barney-k4/`: sistematik negatif sonuçlar ve hipotez haritası
- `reggie-k4/`: kaynak, kanıt ve açık hipotez günlüğü
- `dashboard/`: yerel-first deney defteri ve K1–K3 shadow testleri

Kamuya açık olmayan plaintext/arsiv sızıntılarını çalışma verisi saymıyoruz; plaintext iddiası ile şifreleme yönteminin yeniden üretilebilir kanıtını ayrı tutuyoruz.
