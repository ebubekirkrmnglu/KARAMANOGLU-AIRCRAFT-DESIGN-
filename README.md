# Aircraft Weight, Balance & Stability Analyzer

Sabit kanatlı İHA ve küçük uçaklar için CG, Neutral Point, Static Margin ve denge analizi. Sağ üstte tüm ekranlarda sabit: **KARAMANOĞLU UÇAK TASARIMI**.

## ÇALIŞTIRMA (komut yazmadan)
1. Zip'i bir klasöre çıkarın.
2. **`BASLAT.bat`** dosyasına çift tıklayın. (İlk seferde gerekli kütüphaneleri kendisi kurar, internet gerekir; sonraki açılışlar anında olur.)
   Python kurulu değilse bat dosyası size ne yapacağınızı söyler (python.org ▸ Python 3.11+ ▸ "Add python.exe to PATH" işaretli).
3. İsterseniz **`EXE_OLUSTUR.bat`** ile Python gerektirmeyen TEK dosyalık `dist\AircraftWB.exe` üretin (bir kez, 3-10 dk). Sonra yalnızca o exe'yi istediğiniz yere kopyalayıp çift tıklarsınız.
Hata olursa pencere açılır ve `hata_kaydi.txt` dosyasına yazılır.

İlk deneme için uygulamada **Dosya ▸ Örnek projeyi yükle** yapın.

## Sadece ham ölçüleri girersiniz
Aşama 1'de kanat açıklığı, kök kordu, uç kordu (veya taper oranı), ok mesafesi (veya ok açısı), burun uzunluğu (kanat kökü hücum kenarı X) ve kuyruklar için açıklık/yükseklik, kök kordu, uç kordu (boşsa dikdörtgen), kök hücum kenarı X girilir.
**Uygulama kendisi hesaplar:** kanat alanı S, MAC, MAC hücum kenarı X, AR, taper, yatay/dikey kuyruk alanları, kuyruk aerodinamik merkezi, kanat AC (¼ MAC), kanat/kuyruk CLα (Helmbold), dε/dα, η_t=0.9 varsayılanı.
Aşama 2'ye geçince bu değerler yeşil kutularda hazır gelir ve NP/SM kendiliğinden hesaplanır; elinizde daha iyi bir değer varsa üzerine yazabilirsiniz.

## Nasıl kullanılır (yalnızca ölçü girersiniz, gerisini uygulama hesaplar)
**Aşama 1 – Uçak Konfigürasyonu**
* **Gövde tipi:** Fusiform (damla), Silindirik (yalnız çap), Kutu (yükseklik/genişlik) veya Pod + kuyruk borusu seçin; yalnız ilgili ölçüler sorulur. Hesaplar gövde şeklinden bağımsızdır (gövde etkisi ihmal); gövde ölçüleri yalnız çizim içindir.
* **Kanat:** açıklık + **burnun en ön noktasından kanat kökü hücum kenarına mesafe** + "Kaç airfoil (kesit)?" (1–6). Her airfoil için kord ve LE kayması (offset; XFLR5 sütunu) girilir, ara kesitlerde Y konumu. İsterseniz "Her kesitte T.E. uzaklığı" moduna geçebilirsiniz; değerler otomatik çevrilir.
* **Kuyruk tipi:** Klasik, T-kuyruk, **V-kuyruk**, **A-kuyruk (ters V)**, H-kuyruk (çift dikey) – seçime göre ilgili alanlar açılır, çizim buna göre değişir. V/A kuyrukta panel uzunluğu, kordlar, offset ve dihedral Γ girilir; etkin yatay alan S·cos²Γ, dikey S·sin²Γ alınır.
* **Otomatik hesaplananlar:** kanat tipi, S, MAC, MAC hücum kenarı X, AR, taper, ok açıları, kuyruk alanları, **kuyruk kolu l_t, V_H, V_V**.
* **Kuyruk tasarım rehberi:** kategori seçin (mini İHA, planör, sport, GA); uygulama kuyruk kolunuza göre ideal S_H/S_V, V-kuyruk için ideal Γ ve önerilen açıklık/kord ölçülerini verir, sizinkiyle karşılaştırır. "Önerilen kuyruk ölçülerini forma yaz" ile yeni başlayanlar ideal kuyrukla başlayabilir.
* Sağdaki uçak çizimi yazdığınız her değerle **canlı yenilenir**; bir terime tıklayınca ölçüsü kırmızı gösterilir (kuyruk kolu dahil).

**Aşama 2 – Aerodinamik:** CLα, AC konumları, dε/dα, α₀, α_d geometriden **otomatik** hesaplanır ("Otomatik" kutusunu kaldırıp kendi XFLR5/tünel verinizi yazabilirsiniz). Sizden yalnız η_t (varsayılan 0.9) ve isteğe bağlı gövde katkısı istenir. SM sınırları literatür varsayılanlarıyla gelir.

**Aşama 3 – Ağırlık ve Denge:** Ekipman tablosu (İniş takımı 1/2, Boru 1, 2, 3…, batarya vb.). Sağda ekipman boyutlarına göre **canlı yan/üst önizleme** vardır.

**Örnekler (Dosya menüsü):** Örnek 1 klasik kuyruklu 3 kesitli İHA; Örnek 2 sizin XFLR5 verileriniz (3 kesitli kanat + 35° V-kuyruk). Örnek 2'de gövde ölçüleri, burun→kanat mesafesi ve ekipman yer tutucudur.

## Son güncelleme
- **Birimler SI:** kütle kg, uzunluk m, kuvvet N. Kanat yüklemesi kg/m² (N/m²). Sonuç ve rapor değerleri metre cinsindendir. (Ekipman/geometri giriş formlarında birim seçici kalır.)
- **Kuyruk kolu (tail arm):** MIT 16.01 tanımıyla CG ile kuyruğun ortalama ¼-kord noktası arası. CG, ekipman tablosundan gelir. Önerilen V_H 0.30–0.60, V_V 0.02–0.05 (MIT). RC pratiği: yatay alan ≈ %20–25 S, dikey ≈ yatayın 1/3–1/2'si, AR_h 4–6. (rcplanes.online sayfasına erişilemedi; verileri dahil değildir.)
- **Neutral Point ve Static Margin sayfası:** kavramlar, formül (sizin sayılarınızla), renkli SM ölçeği, sözel yorum ve CG kaydırma önerisi (MIT 16.01, MIT 16.885J).
- **12 – Mekanik:** kanat yüklemesi (üstüne gelince ipucu, tıklayınca açıklama), RC dayanımı (uçuş senaryosu/yük faktörü, güvenlik katsayısı) ve çok borulu lonjeron: her boru için adet, dış çap, et kalınlığı, malzeme (E, σ_u), merkezden başlangıç-bitiş (m); yük borular arasında EI payına göre paylaşılır, borusuz bölge uyarılır.

## Koordinat sistemi
X=0 burun ucu (+ kuyruğa), Y=0 simetri düzlemi (+ sağ kanat), Z=0 gövde referans düzlemi (+ yukarı). Ekipman koordinatları kütle merkezine aittir. Önden bakışta pilotun sağ kanadı resmin SOL tarafında görünür.

## Sınırlar (önemli)
Ön tasarım aracıdır. CG'nin izinli aralıkta olması uçuşa elverişlilik/dinamik kararlılık kanıtı değildir; SM yalnızca boylamsal statik kararlılığı, yanal CG dengesi tek başına yönelme/yatış stabilitesini göstermez. NP modeli kanat + yatay kuyruk (lineer, küçük açı) modelidir; gövde katkısı girilmezse ihmal edilir ve rapora varsayım olarak yazılır (güvenli yol: hedef SM'yi yüksek tutmak). Çizimler şematiktir.

## Geliştirici
`python -m pytest -q` (63 test, arayüz testleri başsız çalışır). Dosyalar: core, analysis, project, plots, diagrams, help_data, report, widgets, tabs_input, tabs_view, main_window, demo.

## Batarya sekmesi (13)
Batarya kapasitesi (mAh), motor(lar), yardımcı bilgisayar, uçuş kontrol kartı ve isimli "diğer elektronikler" akımlarından uçuş süresi: süre = kapasite (Ah) ÷ toplam akım (A); güvenli süre = kapasite × kullanılabilir oran ÷ (akım × güvenlik faktörü). Girişler proje JSON'una kaydedilir.
