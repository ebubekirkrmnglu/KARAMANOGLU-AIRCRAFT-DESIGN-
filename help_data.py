"""Her parametre için: kısa ipucu (tooltip) + ayrıntılı açıklama (ne, nasıl bulunur, tipik değer)."""

def _h(title, short, what, how, typical="", warn=""):
    return dict(title=title, short=short, what=what, how=how, typical=typical, warn=warn)


HELP = {
 # ------------------------------------------------------------ GENEL
 "name": _h("Uçak adı / modeli", "Raporlarda görünecek ad.", "Projenizi tanımlayan isim.", "Serbest metin."),
 "config": _h("Uçak konfigürasyonu", "Kanat/kuyruk düzeni (ör. konvansiyonel, uçan kanat, canard).",
              "Uçağın genel yerleşimi. Bu araç kanat + yatay kuyruk (konvansiyonel) modeline göredir.",
              "Kanat öndeyse ve yatay kuyruk arkadaysa 'konvansiyonel'dir.", "Konvansiyonel, V-kuyruk, T-kuyruk…"),
 "flight_config": _h("Uçuş konfigürasyonu", "Seyir, iniş, kalkış gibi flap/takım durumu.", "Analizin hangi uçuş durumu için yapıldığı.",
                     "Serbest metin (ör. 'Seyir, flap yok')."),
 # ------------------------------------------------------------ GÖVDE
 "fuselage_length": _h("Toplam gövde uzunluğu (L)", "Burun ucundan kuyruk ucuna, gövde ekseni boyunca.",
     "Uçağın en ön noktasından (burun ucu / spinner ucu dahil mi değil mi, tutarlı olun) gövdenin en arka noktasına kadar X mesafesi.",
     "Uçağı yan görünüşte yere paralel tutup şerit metre ile ölçün. Pervane yoksa burun ucu = X=0 noktasıdır.",
     "Kanat açıklığının ~%50–80'i", "Pervane/spinner dahil edilirse X=0 oradan başlar; bütün ekipman ölçüleri aynı noktadan alınmalı."),
 "nose_length": _h("Burun uzunluğu", "Burun ucundan kanat kökü hücum kenarına olan mesafe.",
     "Burun ucu ile kanadın gövdeye bağlandığı yerdeki (kök kord) hücum kenarı arasındaki X mesafesi. Yani kanadın önündeki gövde boyu.",
     "Yan görünüşte, burun ucundan kanadın gövde ile birleştiği hücum kenarına kadar ölçün. Bu değer aynı zamanda kanat kökü hücum kenarı X koordinatıdır.",
     "Gövde uzunluğunun ~%25–40'ı"),
 "fuselage_height": _h("Gövde yüksekliği (yalnız çizim)", "En kalın yerdeki gövde yüksekliği. Hesaba girmez, çizimi gerçeğe yaklaştırır.",
     "Gövdenin en geniş kesitindeki düşey boyu.", "Gövde kesitinde üstten alta ölçün.", "", "Boş bırakılırsa çizim için L'nin %12'si kullanılır."),
 "fuselage_width": _h("Gövde genişliği (yalnız çizim)", "En geniş yerdeki gövde genişliği. Hesaba girmez.",
     "Gövdenin en geniş kesitindeki yan boyu.", "Gövde kesitinde soldan sağa ölçün.", "", "Boş bırakılırsa L'nin %8'i kullanılır."),
 # ------------------------------------------------------------ KANAT
 "span": _h("Kanat açıklığı (b)", "Sol kanat ucundan sağ kanat ucuna toplam mesafe.",
     "İki kanat ucu arasındaki Y yönü mesafe (gövde genişliği dahil).",
     "Kanatları düz konuma getirip uçtan uca ölçün. Dihedral varsa izdüşüm değil düz mesafeyi değil, YATAY izdüşümü alın.", "Küçük İHA: 1.5–3 m"),
 "wing_area": _h("Kanat alanı (S)", "Kanadın üstten görünen toplam alanı (gövdenin içinden geçen kısım DAHİL).",
     "Referans kanat alanı: hücum ve firar kenarları gövdenin içinden devam ettiriliyormuş gibi iki kanat + gövde içi kısmın üstten görünen toplam alanı.",
     "Dikdörtgen kanat: S = b × kord. Trapez kanat: S = (kök kord + uç kord)/2 × b. Formda 'Kök/uç kordundan hesapla' düğmesi bunu yapar.",
     "", "Sadece açık kanat panelleri değil, gövde içinden geçen kısım da dahildir."),
 "mac": _h("Ortalama aerodinamik kord (MAC)", "Kanadın aerodinamik olarak 'ortalama' kord uzunluğu.",
     "Kanadın tamamıyla aynı kaldırma ve moment özelliğini gösteren temsilî kord. Static Margin bu uzunluğa bölünerek yüzde bulunur.",
     "Dikdörtgen kanatta MAC = kord. Trapez kanatta MAC = (2/3)·c_kök·(1+λ+λ²)/(1+λ) , λ = c_uç/c_kök. 'Kök/uç kordundan hesapla' düğmesini kullanabilirsiniz.",
     "", "Ortalama geometrik kord (S/b) ile MAC aynı şey olmayabilir; taper varsa farklıdır."),
 "mac_le_x": _h("MAC hücum kenarı X", "MAC kordunun ön ucunun burun ucundan olan X mesafesi.",
     "MAC kordunun hücum kenarındaki noktasının burun ucuna göre X koordinatı. Kanat aerodinamik merkezi ve NP buna göre bulunur.",
     "Dikdörtgen kanatta = kanat hücum kenarı X. Trapez/oklu kanatta: kök LE X + y_MAC·(uç ofset / yarı açıklık). Hesaplayıcı bunu otomatik yapar.",
     "", "En sık yapılan hata: MAC LE yerine kök kord LE'sini girmek. Oklu/trapez kanatta ikisi farklıdır."),
 "c_root": _h("Kök kordu (c_kök)", "Kanadın gövdeyle birleştiği yerdeki kord uzunluğu.", "Kök kesitte hücum kenarından firar kenarına mesafe (uçuş yönünde).",
     "Kanat kökünde ölçün.", "", "Opsiyonel: çizim ve MAC hesaplayıcı için."),
 "c_tip": _h("Uç kordu (c_uç)", "Kanat ucundaki kord uzunluğu.", "Kanat ucunda hücum–firar kenarı mesafesi.", "Kanat ucunda ölçün.", "", "Opsiyonel."),
 "tip_le_offset": _h("Uç hücum kenarı kayıklığı (ok mesafesi)", "Kanat ucu hücum kenarı, kök hücum kenarından kaç mm geride.",
     "Okluluk (sweep): uç hücum kenarı noktasının X'i − kök hücum kenarı X'i. Ok yoksa 0.", "Üstten bakıp iki hücum kenarı noktasının X farkını ölçün.", "", "Opsiyonel."),

 "taper": _h("Taper oranı (λ = c_uç / c_kök)", "Uç kordunun kök kordına oranı. Uç kordunu girdiyseniz boş bırakın.", "Kanadın uca doğru ne kadar daraldığı. 1 = dikdörtgen kanat.",
     "λ = uç kordu / kök kordu. Uç kordunu bilmiyor ama taper oranını biliyorsanız bunu girin; uç kordunu biz hesaplarız.", "0.4 – 1.0"),
 "le_sweep_deg": _h("Hücum kenarı ok açısı (°)", "Hücum kenarının Y eksenine göre geriye eğimi. Ok mesafesini girdiyseniz boş bırakın.", "Okluluk açısı. Düz kanatta 0°.",
     "Üstten bakıp hücum kenarının, gövdeye dik çizgiyle yaptığı açıyı ölçün. Girerseniz uç kayıklığını biz hesaplarız.", "0° – 30°"),
 "ht_c_root": _h("Yatay kuyruk kök kordu", "Yatay kuyruğun gövdeyle birleştiği yerdeki kord.", "Yatay kuyruk kök kesitinde hücumdan firara mesafe.", "Kuyruk kökünde ölçün.", ""),
 "ht_c_tip": _h("Yatay kuyruk uç kordu", "Yatay kuyruk ucundaki kord. Dikdörtgen kuyrukta boş bırakın.", "Kuyruk ucunda hücumdan firara mesafe.", "Kuyruk ucunda ölçün; boşsa kök kordla aynı kabul edilir (dikdörtgen).", ""),
 "ht_root_le_x": _h("Yatay kuyruk kök hücum kenarı X", "Yatay kuyruk kökünün hücum kenarının burundan X mesafesi.", "Kuyruk hücum kenarının (gövde ile birleştiği yerde) burun ucuna göre X koordinatı.",
     "Burun ucundan kuyruk kök hücum kenarına ölçün. ¼ kord (aerodinamik merkez) noktasını biz hesaplarız.", ""),
 "ht_tip_off": _h("Yatay kuyruk uç kayıklığı", "Yatay kuyruk ucu hücum kenarı, kökten ne kadar geride (ok yoksa 0 / boş).", "Kuyruğun okluluğu.", "İki hücum kenarı noktasının X farkı.", ""),
 "vt_c_root": _h("Dikey kuyruk kök kordu", "Dikey kuyruğun gövdeyle birleştiği yerdeki kord.", "Alt kesitte hücumdan firara mesafe.", "Kuyruk kökünde ölçün.", ""),
 "vt_c_tip": _h("Dikey kuyruk uç kordu", "Dikey kuyruk tepesindeki kord. Dikdörtgense boş bırakın.", "Üst uçtaki kord.", "Boşsa kök kordla aynı kabul edilir.", ""),
 "vt_root_le_x": _h("Dikey kuyruk kök hücum kenarı X", "Dikey kuyruk tabanının hücum kenarının burundan X mesafesi.", "Dikey kuyruk ön alt köşesinin X koordinatı.", "Burun ucundan ölçün.", ""),
 "vt_tip_off": _h("Dikey kuyruk uç kayıklığı", "Dikey kuyruk tepesi hücum kenarı, tabandan ne kadar geride (yoksa 0 / boş).", "Dikey kuyruğun okluluğu.", "İki hücum kenarı noktasının X farkı.", ""),
 # ------------------------------------------------------------ KUYRUK
 "htail_area": _h("Yatay kuyruk alanı (S_t)", "Yatay stabilizer + elevatör toplam üstten görünen alanı.",
     "Yatay kuyruğun (stabilizer ve elevatör) iki yarısının toplam alanı (gövde içinden geçen kısım dahil).",
     "Dikdörtgense açıklık × kord. Trapez ise (kök+uç)/2 × açıklık.", "Kanat alanının %15–25'i"),
 "htail_span": _h("Yatay kuyruk açıklığı", "Yatay kuyruğun uçtan uca genişliği (yalnız çizim).", "İki yatay kuyruk ucu arası mesafe.", "Uçtan uca ölçün.", "", "Boş bırakılırsa çizim için S_t'den tahmin edilir."),
 "htail_x": _h("Yatay kuyruk konumu X (¼ kord noktası)", "Yatay kuyruğun ortalama kordunun %25'inin burundan X mesafesi.",
     "Yatay kuyruğun aerodinamik merkezi (AC), kuyruk kordunun ön ucundan %25 arkada kabul edilir. Bu noktanın burun ucuna olan X uzaklığı.",
     "Kuyruk hücum kenarının X'ini ölçün, kuyruk kord uzunluğunun %25'ini ekleyin (kord 160 mm ise +40 mm).", "", "Hücum kenarı X ile karıştırmayın."),
 "htail_z": _h("Yatay kuyruk konumu Z", "Yatay kuyruğun Z=0 gövde referans düzleminden yüksekliği.", "Kuyruğun gövde referans düzlemine göre düşey konumu (yukarı +).",
     "Referans düzleminden kuyruğun orta çizgisine düşey ölçün.", "", "Yalnız çizimde kullanılır."),
 "vtail_area": _h("Dikey kuyruk alanı (S_v)", "Dikey stabilizer + rudder yan görünüş alanı.", "Dikey kuyruğun yandan görünen toplam alanı.",
     "Yükseklik × ortalama kord.", "Kanat alanının %7–12'si"),
 "vtail_height": _h("Dikey kuyruk yüksekliği", "Dikey kuyruğun gövde üstünden uca yüksekliği (yalnız çizim).", "Dikey kuyruğun gövdeden yukarı doğru boyu.", "Dikey olarak ölçün.", "", "Boş bırakılırsa S_v'den tahmin edilir."),
 "vtail_x": _h("Dikey kuyruk konumu X (¼ kord)", "Dikey kuyruk kordunun %25 noktasının burundan X mesafesi.", "Dikey kuyruğun ¼ kord noktasının X'i.", "Hücum kenarı X + kordun %25'i.", "", "Yalnız çizimde kullanılır."),
 # ------------------------------------------------------------ UÇUŞ
 "v_design": _h("Tasarım uçuş hızı", "Normal seyir hızı (m/s).", "Aracın en çok uçacağı hız. Raporda gösterilir; kanat yüklemesi hesabı kontrol amaçlıdır.", "Görev profilinden veya performans hesabından."),
 "v_min": _h("Minimum uçuş hızı", "Stall hızı veya güvenli en düşük hız (m/s).", "Aracın uçabildiği en düşük hız.", "V_stall = √(2W/(ρ·S·CLmax))."),
 "v_max": _h("Maksimum uçuş hızı", "Güvenli en yüksek hız (m/s).", "Yapısal ve güç açısından izinli en yüksek hız.", "Üretici/tasarım verisi."),
 "w_design": _h("Tasarım uçuş kütlesi", "Seyirdeki uçak kütlesi (kg).", "Normal görevdeki toplam kütle. Ekipman toplamı ile karşılaştırılır.", "Tüm parçaları tartıp toplayın."),
 "w_mtow": _h("Maksimum kalkış kütlesi", "İzin verilen en yüksek kalkış kütlesi (kg).", "Aşılmaması gereken toplam kütle sınırı.", "Yapısal/performans tasarımından."),
 # ------------------------------------------------------------ AERO
 "a_w": _h("Kanat kaldırma eğimi (CLα,w)", "Kanadın hücum açısı arttıkça kaldırma katsayısının artış hızı (1/rad).",
     "CL–α grafiğinin doğrusal bölgesindeki eğimi. Kanat ne kadar 'hızlı' kaldırma kazanır sorusunun cevabı.",
     "(1) 'CLα hesapla' düğmesi (Helmbold formülü: AR ve okluluktan). (2) XFLR5/AVL gibi yazılımla CL–α eğrisinin eğimi. (3) Rüzgâr tüneli. (4) Kabaca: a ≈ 2π·AR/(2+√(4+AR²)).",
     "AR=6→~4.4, AR=9→~5.0, AR=12→~5.3 (1/rad)", "Derece değil radyan başına verilir. 0.09/° ≈ 5.2/rad."),
 "a_t": _h("Yatay kuyruk kaldırma eğimi (CLα,t)", "Yatay kuyruğun kaldırma eğimi (1/rad).", "Kuyruk yüzeyinin hücum açısına duyarlılığı. Kuyruk düşük narinlikli olduğundan kanattan küçüktür.",
     "'Kuyruk CLα hesapla' düğmesi: kuyruğun AR'si (açıklık²/alan) ile Helmbold formülü. Ya da XFLR5 ile.", "AR_t=3→~3.2, AR_t=4→~3.6 (1/rad)", "Kuyruk AR'si kanattan düşüktür; kanat değerini kullanmayın."),
 "x_ac_w": _h("Kanat aerodinamik merkezi X (x_ac,w)", "Kanatta hücum açısı değişince momentin değişmediği nokta (burundan X).",
     "Subsonik hızlarda kanat aerodinamik merkezi MAC'ın ön ucundan ~%25 arkadadır. Burun ucuna göre X mesafesi gerekir.",
     "x_ac,w = MAC hücum kenarı X + 0.25·MAC. 'Kanat AC = MAC'nin %25'i' düğmesi bunu doldurur. Gövdenin etkisi dahil edilmişse 'kanat-gövde AC'dir.", "0.25·MAC",
     "MAC LE'yi kök kord LE'si ile karıştırırsanız NP yanlış çıkar."),
 "x_ac_t": _h("Yatay kuyruk aerodinamik merkezi X (x_ac,t)", "Yatay kuyruğun ¼ kord noktasının burundan X mesafesi.", "Kuyruk yüzeyinin aerodinamik merkezi, kuyruk MAC'ının %25'idedir.",
     "Aşama 1'de yatay kuyruk X'i (¼ kord) girdiyseniz 'Kuyruk AC = Aşama 1' düğmesi doldurur.", "~0.25·kuyruk MAC"),
 "eta_t": _h("Kuyruk etkinlik katsayısı (η_t)", "Kuyruğa gelen dinamik basıncın serbest akıma oranı (q_t/q).",
     "Kuyruk, kanat ve gövdenin izinde kaldığı için daha yavaş akış görebilir. η_t = 1 tam serbest akım demektir.",
     "Pervane izi/gövde gölgesi yoksa 0.9–1.0 kabul edilir. CFD veya tünel ile ölçülür.", "0.9 (konvansiyonel), 0.95–1.0 (T-kuyruk)", "1.0'dan büyük değerler özel durumlar (pervane izi) içindir."),
 "deps_dalpha": _h("Downwash gradyanı (dε/dα)", "Kanat hücum açısı 1° artınca kuyruğa gelen akışın aşağı doğru sapma artışı.",
     "Kanadın arkasındaki akış aşağı döner (downwash). Kuyruğun hücum açısı bu yüzden azalır; 1−dε/dα kuyruğun etkili kalan kısmıdır.",
     "'dε/dα hesapla' düğmesi: dε/dα ≈ 2·CLα,w/(π·AR_w). Daha hassas: Nelson/DATCOM abakları veya XFLR5.", "0.25–0.5", "Kuyruk kanat izinde yüksekteyse değer küçülür."),
 "fuselage_np_shift": _h("Gövde katkısı (ΔX_NP)", "Gövdenin NP'yi ne kadar öne (−) taşıdığı.",
     "Kanadın önündeki kalın gövde akışı yukarı saptırarak kararlılığı azaltır (NP öne gider). Yalnız kanat+kuyrukla bulunan NP gerçekte daha arkada kalır, yani hesap olduğundan daha kararlı gösterir.",
     "(1) Yarı ampirik yöntemler: Multhopp / Gilruth, USAF DATCOM. (2) Gövdeyi modelleyen CFD/panel yöntemleri veya rüzgâr tüneli. (3) Güvenli yol: boş bırakın (ihmal) ve hedef SM'yi yüksek seçin: eCalc, gövde ihmal edilince %10–17.5, gövde hesaba katılınca %5–12.5 öneriyor; kalın gövde kanadın önündeyse +%5–8 ekleyin.",
     "Genelde MAC'ın %2–8'i kadar öne (negatif)", "Değer girerseniz NP'ye eklenir (negatif = öne). Boş bırakırsanız ihmal edilir ve rapora varsayım olarak yazılır."),
 "alpha0": _h("Sıfır kaldırma hücum açısı (α₀)", "CL = 0 olduğu hücum açısı (°).", "Kanat profilinin kaldırma üretmediği açı. Simetrik profilde 0°, kamburlu profilde negatiftir.",
     "Profil verisinden (airfoiltools.com, XFOIL). NACA 0012: 0°; NACA 2412: yaklaşık −2°.", "−4° … 0°", "Bilgi amaçlıdır; NP/SM hesabına girmez."),
 "alpha_design": _h("Tasarım hücum açısı (α_d)", "Seyirde uçağın uçtuğu hücum açısı (°).", "Tasarım hızı ve ağırlığındaki dengeli uçuş açısı.", "CL_seyir = 2W/(ρV²S) ve CL = a·(α−α₀) ile.", "0° … 5°", "Bilgi amaçlıdır; NP/SM hesabına girmez."),
 "sm_allow_min": _h("İzinli SM – minimum", "Bunun altında kuyruk ağır/riskli sayılır (oran, ör. 0.05 = %5).",
     "CG'nin NP'ye en fazla ne kadar yaklaşabileceği. Static Margin = (X_NP − X_CG)/MAC.",
     "Literatür: çoğu uçak %5–15 MAC (Flite Test, eCalc, UAV tasarım kılavuzları). %5'in altı 'huzursuz/hassas', negatif kararsızdır. Varsayılan: 0.05.", "0.05", "CG'yi asla NP'nin gerisine koymayın."),
 "sm_allow_max": _h("İzinli SM – maksimum", "Bunun üstünde çok burun ağır/hantal sayılır.", "Aşırı SM, elevatör yetkisini azaltır; kalkış/inişte burun kaldırılamayabilir, trim sürtünmesi artar.",
     "Kaynaklara göre %20'nin üstü 'ağır/hantal'. Varsayılan: 0.20.", "0.20"),
 "sm_target_min": _h("Hedef SM – minimum", "Hedef aralığın alt sınırı.", "Bu araç CG'yi hedef aralığa getirmeyi amaçlar (yeşil bölge).",
     "BYU Aeronautics Club: tipik küçük İHA %12–15. eCalc: gövde ihmal edilirse %10–17.5. Varsayılan: 0.10.", "0.10"),
 "sm_target_max": _h("Hedef SM – maksimum", "Hedef aralığın üst sınırı.", "Daha yüksek SM daha kararlı, daha yavaş tepki demektir.", "Varsayılan: 0.15.", "0.15"),
 "y_allow": _h("İzinli yanal CG sapması (±)", "Yanal CG'nin simetri düzleminden en fazla ne kadar uzaklaşabileceği.",
     "Y_CG = Σ(m·y)/Σm. Bir kanat hep ağırsa sürekli aileron trimi gerekir.", "Literatürde standart bir değer yok; başlangıç önerisi kanat açıklığının %1'idir. Kendi tolerans analizinize göre değiştirin.", "≈ %1·b"),
 "y_target": _h("Hedef yanal CG sapması (±)", "Yeşil bölge yarı genişliği.", "İdeal olarak 0 (simetri düzlemi). Üretim/ölçüm hassasiyetiniz kadar tolerans verin.",
     "Başlangıç önerisi kanat açıklığının %0.25'i.", "≈ %0.25·b"),
 # ------------------------------------------------------------ EKİPMAN
 "eq_mass": _h("Ekipman kütlesi (kg)", "Parçanın kütlesi, kilogram.", "Parçayı kablosu/bağlantıları ile tartın.", "Hassas terazi."),
 "eq_x": _h("X koordinatı (mm)", "Parçanın KÜTLE MERKEZİNİN burun ucundan arkaya mesafesi.", "Parça simetrikse geometrik merkezidir. Burun ucu X=0'dır, + yön kuyruğa doğru.",
     "Parçanın orta noktasının burun ucundan ölçülen mesafesi. Farklı referanstan ölçtüyseniz alttaki 'Referans dönüştürücü'yü kullanın.", "", "Parçanın ön ucunu değil KÜTLE MERKEZİNİ girin."),
 "eq_y": _h("Y koordinatı (mm)", "Kütle merkezinin simetri düzleminden yanal mesafesi (+ sağ kanat, − sol kanat).", "Orta eksendeki parçalar için 0.", "Gövde orta çizgisinden sağa (+) / sola (−) ölçün."),
 "eq_z": _h("Z koordinatı (mm)", "Kütle merkezinin Z=0 gövde referans düzlemine düşey mesafesi (+ yukarı).", "Referans düzlemini siz seçersiniz (ör. gövde orta çizgisi).", "Düşey ölçün; aşağıdaysa negatif."),
 "eq_dim": _h("Uzunluk / Genişlik / Yükseklik (mm)", "Parçanın kutu boyutları; yalnız çizimde kullanılır.", "Uzunluk = X yönü, Genişlik = Y yönü, Yükseklik = Z yönü.", "Parçanın dış ölçüleri."),
 "eq_fixed": _h("Sabit", "İşaretliyse otomatik dengeleme ve sürükleme bu parçayı taşımaz.", "Motor, iniş takımı, servo gibi yeri değişemeyen parçalar için.", "Kutuyu işaretleyin."),
 "eq_range": _h("X/Y min–maks (mm)", "Parçanın konumunun serbestçe değişebileceği aralık.", "Otomatik dengeleme ve sürükleme bu sınırlar içinde kalır.", "Parçanın fiziksel olarak sığabileceği en ön/en arka (veya sol/sağ) konum."),
 "eq_tube": _h("Boru ekipmanı", "Boru 1, Boru 2, … olarak numaralanır; her birinin kütlesi ve KÜTLE MERKEZİ koordinatı girilir.",
     "Karbon boru, kuyruk borusu, kanat ana borusu gibi borular. Düz ve homojen boruda kütle merkezi tam orta noktadadır.",
     "Boy X yönündeyse: Uzunluk=boy, Genişlik=Yükseklik=çap. Boy Y yönündeyse (kanat borusu): Genişlik=boy, Uzunluk=Yükseklik=çap. X, Y, Z = borunun orta noktası."),
 "eq_gear": _h("İniş takımı 1 / 2", "İniş takımı iki ayrı kalem olarak girilir.", "Genelde İniş takımı 1 = ön (burun) takımı, İniş takımı 2 = ana takım. Tekerlekler dahil toplam kütle ve kütle merkezi girilir.",
     "Ana takım iki yandaysa sağ-sol ayrı ayrı veya simetri düzleminde toplam olarak girebilirsiniz."),
}


COMPUTED = {"wing_area", "mac", "mac_le_x", "htail_area", "htail_x", "vtail_area", "vtail_x"}
AUTO = {"a_w", "a_t", "x_ac_w", "x_ac_t", "eta_t", "deps_dalpha"}
LABELS = {
 "name": "Uçak adı / modeli", "config": "Uçak konfigürasyonu", "flight_config": "Uçuş konfigürasyonu",
 "fuselage_length": "Gövde uzunluğu (L)", "nose_length": "Burun uzunluğu (kanat kökü LE X)", "fuselage_height": "Gövde yüksekliği (çizim)", "fuselage_width": "Gövde genişliği (çizim)",
 "span": "Kanat açıklığı (b)", "c_root": "Kanat kök kordu", "c_tip": "Kanat uç kordu", "taper": "Taper oranı (c_uç / c_kök)", "tip_le_offset": "Uç LE kayıklığı (ok mesafesi)",
 "le_sweep_deg": "Hücum kenarı ok açısı (°)", "wing_area": "Kanat alanı S  [hesaplanır]", "mac": "MAC  [hesaplanır]", "mac_le_x": "MAC hücum kenarı X  [hesaplanır]",
 "htail_span": "Yatay kuyruk açıklığı", "ht_c_root": "Yatay kuyruk kök kordu", "ht_c_tip": "Yatay kuyruk uç kordu", "ht_root_le_x": "Yatay kuyruk kök LE X",
 "ht_tip_off": "Yatay kuyruk uç LE kayıklığı", "htail_z": "Yatay kuyruk Z", "htail_area": "Yatay kuyruk alanı  [hesaplanır]", "htail_x": "Yatay kuyruk AC X (¼ kord)  [hesaplanır]",
 "vtail_height": "Dikey kuyruk yüksekliği", "vt_c_root": "Dikey kuyruk kök kordu", "vt_c_tip": "Dikey kuyruk uç kordu", "vt_root_le_x": "Dikey kuyruk kök LE X",
 "vt_tip_off": "Dikey kuyruk uç LE kayıklığı", "vtail_area": "Dikey kuyruk alanı  [hesaplanır]", "vtail_x": "Dikey kuyruk ¼ kord X  [hesaplanır]",
 "v_design": "Tasarım hızı (m/s)", "v_min": "Minimum hız (m/s)", "v_max": "Maksimum hız (m/s)", "w_design": "Tasarım kütlesi (kg)", "w_mtow": "Maks. kalkış kütlesi (kg)",
 "a_w": "Kanat CLα (1/rad)", "a_t": "Kuyruk CLα (1/rad)", "x_ac_w": "Kanat AC X", "x_ac_t": "Kuyruk AC X", "eta_t": "Kuyruk etkinliği η_t", "deps_dalpha": "Downwash dε/dα",
 "fuselage_np_shift": "Gövde katkısı ΔX_NP (isteğe bağlı)", "alpha0": "Sıfır kaldırma açısı α₀ (°)", "alpha_design": "Tasarım hücum açısı (°)",
 "sm_allow_min": "İzinli SM – min", "sm_allow_max": "İzinli SM – maks", "sm_target_min": "Hedef SM – min", "sm_target_max": "Hedef SM – maks",
 "y_allow": "İzinli yanal CG ±", "y_target": "Hedef yanal CG ±"}


def label(key: str) -> str:
    return LABELS.get(key) or HELP[key]["title"]


def _base(key):
    return key.split(":")[0]


HELP_FUS = {}


def _hv(key, variant):
    return HELP_FUS.get((_base(key), variant)) if variant else None


def tooltip(key: str, variant=None) -> str:
    h = _hv(key, variant) or HELP.get(_base(key))
    return f"<b>{h['title']}</b><br>{h['short']}<br><i>(Ayrıntı için tıklayın)</i>" if h else ""


def html(key: str, variant=None) -> str:
    h = _hv(key, variant) or HELP.get(_base(key))
    if not h: return ""
    k = key.split(":")[1] if ":" in key else ""
    t = f"<h3 style='color:#1f3b66'>{h['title']}{(' – airfoil ' + k) if k else ''}</h3><p><b>Nedir?</b> {h['what']}</p><p><b>Kendi uçağım için nasıl bulurum?</b> {h['how']}</p>"
    if h["typical"]: t += f"<p><b>Tipik değer:</b> {h['typical']}</p>"
    if h["warn"]: t += f"<p style='color:#a05a00'><b>Dikkat:</b> {h['warn']}</p>"
    if key in COMPUTED: t += "<p style='color:#1f7a3a'><b>Bu değeri siz girmezsiniz:</b> yukarıdaki kord/açıklık/konum sayılarından uygulama otomatik hesaplar. Resim yalnızca neyi ifade ettiğini gösterir.</p>"
    if key in AUTO: t += "<p style='color:#1f7a3a'><b>Otomatik hesaplanır:</b> geometrinizden hesaplanıp kutuya yazılır. Elinizde daha iyi bir değer varsa (XFLR5, tünel, CFD) üzerine yazabilirsiniz.</p>"
    return t


SM_LITERATURE = ("<p><b>Static Margin (SM) literatür özeti</b> – SM = (X_NP − X_CG)/MAC; CG'nin NP'nin ne kadar önünde olduğunu MAC yüzdesi olarak verir. "
    "Boylamsal STATİK kararlılığın ölçüsüdür: pozitif = uçak bozulunca eski hücum açısına dönmeye çalışır.</p><ul>"
    "<li>Çoğu uçak: <b>%5–15 MAC</b> (Flite Test, Instructables, UAV tasarım kılavuzları). %5 sınırlı kararlılık, %15 çok kararlı.</li>"
    "<li>Tipik küçük İHA: <b>%12–15</b> (BYU Aeronautics Club).</li>"
    "<li>eCalc cgCalc: gövde hesaba katılırsa <b>%12.5…5</b>, ihmal edilirse <b>%17.5…10</b>; kalın gövde kanat önündeyse +%5–8.</li>"
    "<li>%5'in altı huzursuz/hassas, %20'nin üstü hantal (elevatör yetkisi azalır, trim sürtünmesi artar).</li></ul>"
    "<p>Bu yüzden varsayılanlar: izinli <b>%5–20</b>, hedef <b>%10–15</b> (gövde katkısı ihmal edildiği varsayımıyla muhafazakâr). Kendi uçağınız için değiştirebilirsiniz.</p>")


HELP.update({
 "nose_length": _h("Burun uzunluğu", "Burun ucundan, gövdenin tam kalınlığa ulaştığı yere kadar (burun konisi).",
     "Gövdenin en ucundan başlayıp tam kesit kalınlığına ulaştığı noktaya kadar olan X mesafesi. Çizimde burnun ne kadar sivri/uzun olduğunu belirler; kanat konumu ayrıca airfoil T.E. uzaklığından bulunur.",
     "Yan görünüşte burun ucundan, gövde üst/alt çizgisinin düzleştiği (kalınlığın sabitlendiği) yere kadar ölçün.", "Gövde uzunluğunun %10–25'i", "Kanadın önündeki gövde boyu ile karıştırmayın."),
 "tail_cone": _h("Arka konik bölüm uzunluğu", "Gövdenin daralmaya başladığı yerden kuyruk ucuna kadar.", "Gövde kesitinin kuyruğa doğru küçüldüğü bölümün X uzunluğu. Yalnız çizimi etkiler.", "Yan görünüşte gövdenin daralmaya başladığı yerden kuyruk ucuna ölçün.", "Gövde uzunluğunun %25–45'i"),
 "tail_h": _h("Kuyruk ucu yüksekliği", "Gövdenin en arka ucundaki düşey boyu.", "Kuyruk ucunda gövdenin yüksekliği. Yalnız çizim.", "Kuyruk ucunda düşey ölçün.", "Genelde gövde yüksekliğinin %10–30'u"),
 "tail_w": _h("Kuyruk ucu genişliği", "Gövdenin en arka ucundaki yan boyu.", "Kuyruk ucunda gövdenin genişliği. Yalnız çizim.", "Kuyruk ucunda yatay ölçün."),
 "af_count": _h("Kaç airfoil (kesit)?", "Kanat boyunca kordun/profilin değiştiği kesit sayısı.",
     "Kanadı kökten uca bölen kesitlerin sayısı. 1 = boyunca aynı kord (dikdörtgen kanat). 2 = kök + uç (trapez kanat). 3 veya daha fazla = ara kesitler (ör. dikdörtgen iç panel + trapez dış panel).",
     "Kökten uca doğru, kordun veya okluluğun değiştiği her yeri bir kesit sayın; kök ve uç her zaman kesittir. Sayıyı seçince aşağıda 'Airfoil 1, 2, 3…' başlıkları açılır.", "1–3"),
 "af_name": _h("Profil adı (isteğe bağlı)", "Airfoil adı, ör. NACA 2412.", "Kesitte kullanılan kanat profili. NACA 4 haneli yazarsanız sıfır kaldırma açısı α₀ otomatik hesaplanır.", "Profil verisinden/çizimlerinizden okuyun.", "NACA 2412, NACA 0012, Clark Y…", "NACA 4 hane dışındakiler için α₀'ı Aşama 2'de kendiniz girin."),
 "af_y": _h("Y konumu", "Bu kesitin simetri düzleminden (gövde orta çizgisi) kanat ucuna doğru uzaklığı.",
     "Kesitin kanat boyunca nerede olduğu. İlk airfoil kök (Y=0), son airfoil kanat ucu (açıklığın yarısı) olduğu için bunlar otomatiktir; yalnız ara kesitler için sorulur.",
     "Gövde orta çizgisinden o kesite kadar, kanat boyunca ölçün.", "", "Sağ kanat ölçüsü girin; sol kanat simetrik kabul edilir."),
 "af_chord": _h("Kord uzunluğu (c)", "O kesitte hücum kenarından firar kenarına mesafe.", "Airfoilin burnundan (LE) kuyruğuna (TE) uçuş yönündeki uzunluğu.", "O kesitte hücum kenarından firar kenarına ölçün."),
 "af_te": _h("T.E. uzaklığı", "Bu airfoilin firar kenarının (T.E.) UÇAK BURUN UCUNA olan X uzaklığı.",
     "Trailing edge = firar kenarı. Bu kesitin firar kenarı noktasının uçak burun ucundan arkaya doğru X mesafesi. Hücum kenarı X = T.E. uzaklığı − kord. Böylece kanadın konumu, okluluğu ve MAC'ı otomatik bulunur.",
     "Uçağı yandan/üstten tutup burun ucundan o kesitin firar kenarına şerit metre ile ölçün.", "", "Hücum kenarı uzaklığı değil, FİRAR kenarı uzaklığıdır."),
 "ht_span": _h("Yatay kuyruk açıklığı", "Yatay kuyruğun uçtan uca genişliği.", "Yatay stabilizerin iki ucu arası mesafe.", "Uçtan uca ölçün."),
 "ht_c_root": _h("Yatay kuyruk kök kordu", "Gövde orta çizgisindeki kord.", "Yatay kuyruğun simetri düzlemindeki kord uzunluğu.", "Orta çizgide hücum–firar kenarı mesafesi."),
 "ht_c_tip": _h("Yatay kuyruk uç kordu", "Kuyruk ucundaki kord.", "Yatay kuyruğun ucundaki kord uzunluğu.", "Uçta ölçün (dikdörtgense kök ile aynı)."),
 "ht_root_le": _h("Yatay kuyruk kök hücum kenarı X", "Kök kordunun hücum kenarının burundan X uzaklığı.", "Yatay kuyruğun orta çizgideki hücum kenarı noktasının burun ucuna olan mesafesi.", "Burun ucundan kuyruk hücum kenarına ölçün."),
 "ht_tip_off": _h("Yatay kuyruk ok mesafesi", "Uç hücum kenarı, kök hücum kenarından ne kadar geride (ok yoksa 0).", "Uç hücum kenarı X − kök hücum kenarı X.", "Üstten iki hücum kenarı noktasının X farkı.", "", "Boş = 0 (oksuz)."),
 "ht_z": _h("Yatay kuyruk Z konumu", "Yatay kuyruğun Z=0 gövde referans düzleminden yüksekliği.", "Referans düzleminden kuyruk orta çizgisine düşey mesafe (yukarı +).", "Düşey ölçün."),
 "vt_height": _h("Dikey kuyruk yüksekliği", "Dikey kuyruğun gövdeden uca yüksekliği.", "Gövde üst yüzeyinden dikey kuyruğun ucuna düşey mesafe.", "Düşey ölçün."),
 "vt_c_root": _h("Dikey kuyruk kök kordu", "Gövdeye bağlandığı yerdeki kord.", "Dikey kuyruğun kökündeki kord uzunluğu.", "Kökte ölçün."),
 "vt_c_tip": _h("Dikey kuyruk uç kordu", "Üstteki uç kord.", "Dikey kuyruğun ucundaki kord uzunluğu.", "Uçta ölçün."),
 "vt_root_le": _h("Dikey kuyruk kök hücum kenarı X", "Kök hücum kenarının burundan X uzaklığı.", "Dikey kuyruğun gövdeye bağlandığı hücum kenarı noktasının X'i.", "Burun ucundan ölçün."),
 "vt_tip_off": _h("Dikey kuyruk ok mesafesi", "Uç hücum kenarı kökten ne kadar geride.", "Uç hücum kenarı X − kök hücum kenarı X.", "Yandan iki hücum kenarı noktasının X farkı.", "", "Boş = 0."),
 # ---- uygulamanın HESAPLADIĞI değerler (tıklanınca ne olduğunu gösterir)
 "taper": _h("Taper oranı (λ)", "Uç kordunun kök kordına oranı.", "λ = c_uç / c_kök. 1 = dikdörtgen, 0'a yakın = sivri uç.", "Uygulama kesitlerinizden otomatik hesaplar."),
 "sweep": _h("Ok açısı (Λ)", "Hücum kenarının yatayla yaptığı açı (geri ok +).", "Λ_LE = atan((uç LE X − kök LE X)/yarı açıklık). Ayrıca ¼ kord oku hesaplanır.", "Otomatik hesaplanır."),
 "ar": _h("Narinlik (AR)", "Açıklığın karesinin alana oranı.", "AR = b²/S. Uzun ince kanat → yüksek AR → daha yüksek CLα.", "Otomatik hesaplanır."),
 "y_mac": _h("MAC'ın Y konumu", "MAC'ın bulunduğu kanat kesitinin orta çizgiye uzaklığı.", "Alanın ağırlık merkezinin Y koordinatı.", "Otomatik hesaplanır."),
 "ht_area": _h("Yatay kuyruk alanı (S_t)", "Yatay kuyruğun toplam üstten görünen alanı (gövde içinden geçen kısım dahil).", "Kök/uç kord ve açıklıktan hesaplanır: S_t = (c_kök + c_uç)/2 × b_t.", "Otomatik hesaplanır.", "Kanat alanının %15–25'i"),
 "vt_area": _h("Dikey kuyruk alanı (S_v)", "Dikey kuyruğun yan görünüş alanı.", "S_v = (c_kök + c_uç)/2 × yükseklik.", "Otomatik hesaplanır.", "Kanat alanının %7–12'si"),
 "wing_type": _h("Kanat tipi", "Kesit değerlerinizden uygulamanın belirlediği kanat planform tipi.", "Taper, ok açısı ve kesit sayısına bakılarak dikdörtgen / trapezoidal / oklu / delta / eliptik'e yakın / çok panelli olarak sınıflandırılır.", "Otomatik."),
})
for _k, _v in (("wing_area", "Kanat alanı (S)"), ("mac", "Ortalama aerodinamik kord (MAC)"), ("mac_le_x", "MAC hücum kenarı X")):
    HELP[_k]["how"] = "Siz girmezsiniz: uygulama airfoil kesitlerinizden (kord, T.E. uzaklığı, Y konumu) otomatik hesaplar. " + HELP[_k]["how"].split(".")[0] + "."

LABEL = {"name": "Uçak adı / modeli", "config": "Uçak konfigürasyonu", "flight_config": "Uçuş konfigürasyonu", "fuselage_length": "Gövde uzunluğu (L)",
         "nose_length": "Burun uzunluğu", "tail_cone": "Arka konik bölüm uzunluğu", "fuselage_height": "Gövde yüksekliği", "fuselage_width": "Gövde genişliği",
         "tail_h": "Kuyruk ucu yüksekliği", "tail_w": "Kuyruk ucu genişliği", "span": "Kanat açıklığı (b)", "af_count": "Kaç airfoil (kesit)?", "af_name": "Profil adı (ops.)",
         "af_y": "Y konumu", "af_chord": "Kord uzunluğu (c)", "af_te": "T.E. uzaklığı", "ht_span": "Açıklık (b_t)", "ht_c_root": "Kök kordu", "ht_c_tip": "Uç kordu",
         "ht_root_le": "Kök hücum kenarı X", "ht_tip_off": "Ok mesafesi (uç LE kayması)", "ht_z": "Z konumu", "vt_height": "Yükseklik", "vt_c_root": "Kök kordu",
         "vt_c_tip": "Uç kordu", "vt_root_le": "Kök hücum kenarı X", "vt_tip_off": "Ok mesafesi (uç LE kayması)", "v_design": "Tasarım hızı (m/s)", "v_min": "Minimum hız (m/s)",
         "v_max": "Maksimum hız (m/s)", "w_design": "Tasarım kütlesi (kg)", "w_mtow": "Maks. kalkış kütlesi (kg)", "a_w": "Kanat CLα (1/rad)", "a_t": "Kuyruk CLα (1/rad)",
         "x_ac_w": "Kanat AC konumu X", "x_ac_t": "Kuyruk AC konumu X", "eta_t": "Kuyruk etkinliği η_t", "deps_dalpha": "Downwash dε/dα", "fuselage_np_shift": "Gövde katkısı ΔX_NP",
         "alpha0": "Sıfır kaldırma açısı α₀ (°)", "alpha_design": "Tasarım hücum açısı (°)", "sm_allow_min": "İzinli SM – min", "sm_allow_max": "İzinli SM – maks",
         "sm_target_min": "Hedef SM – min", "sm_target_max": "Hedef SM – maks", "y_allow": "İzinli yanal CG ±", "y_target": "Hedef yanal CG ±"}


def label(key: str) -> str:
    return LABEL.get(_base(key), HELP[_base(key)]["title"])

HELP["a_w"]["how"] = "Uygulama otomatik hesaplar: Aşama 1'deki narinlik (AR) ve ok açısından Helmbold formülü. Daha hassas verin varsa (XFLR5/AVL CL–α eğrisinin eğimi, rüzgâr tüneli) 'Otomatik' kutusunu kaldırıp kendi değerinizi yazın."
HELP["a_t"]["how"] = "Uygulama otomatik hesaplar: yatay kuyruğun AR'si (açıklık²/alan) ve ok açısından Helmbold formülü. Kendi verinizi yazmak için 'Otomatik' kutusunu kaldırın."
HELP["x_ac_w"]["how"] = "Uygulama otomatik hesaplar: MAC hücum kenarı X + 0.25·MAC (MAC'ı kesitlerinizden kendisi bulur). Gövde etkisi dahil kendi AC değeriniz varsa 'Otomatik'i kaldırıp yazın."
HELP["x_ac_t"]["how"] = "Uygulama otomatik hesaplar: yatay kuyruk kök/uç kordundan kuyruk MAC'ını bulur, hücum kenarına +0.25·MAC ekler."
HELP["deps_dalpha"]["how"] = "Uygulama otomatik hesaplar: dε/dα ≈ 2·CLα,w/(π·AR_w). Daha hassas değer (Nelson/DATCOM abakları, XFLR5) için 'Otomatik'i kaldırıp yazın."
HELP["alpha0"]["how"] = "1. airfoil adı NACA 4 haneli ise (ör. NACA 2412) ince profil teorisiyle otomatik hesaplanır. Başka profilde airfoiltools.com/XFOIL'den okuyup 'Otomatik'i kaldırarak yazın."
HELP["alpha_design"]["how"] = "Otomatik: CL = 2W/(ρV²S) (ISA deniz seviyesi) ve α = α₀ + CL/CLα. Tasarım kütlesi ve hızı Aşama 1'de, α₀ yukarıda gerekir."


# =================================================================== gövde tipi, kanat konumu, kuyruk tipleri, kuyruk rehberi
HELP.update({
 "fus_type": _h("Gövde tipi", "Gövdenizin şekline uygun tipi seçin; yalnız ilgili ölçüler sorulur.",
     "Silindirik (boru/çubuk gövde): tek çap. Kutu: dikdörtgen kesit. Fusiform: burun ve kuyruğa doğru daralan damla gövde. Pod + boru: kısa gövde ve ince kuyruk borusu.",
     "Uçağınıza en çok benzeyen tipi seçin. Hesaplar (NP, kuyruk kolu, hacim katsayıları) gövde şeklinden bağımsızdır; gövde ölçüleri yalnız çizim içindir. Çok sade bir gövdede yalnız uzunluk ve çap yeterlidir.",
     "", "Gövde etkisi hesaba katılmaz (küçük RC uçaklarda genelde ihmal edilebilir); isterseniz Aşama 2'de ΔX_NP girebilirsiniz."),
 "fus_d": _h("Gövde çapı (D)", "Silindirik gövdenin dış çapı.", "Silindir kesitin dış çapı. Çizimde hem yan hem üst görünüşte bu ölçü kullanılır.", "En kalın yerde çapı ölçün.", "", "Yalnız çizim."),
 "pod_len": _h("Pod uzunluğu", "Kalın gövde (pod) kısmının uzunluğu, kuyruk borusu hariç.", "Pod + boru tipinde burundan kuyruk borusunun başladığı yere kadar olan kalın bölümün boyu.", "Burun ucundan borunun başladığı yere ölçün."),
 "boom_d": _h("Kuyruk borusu çapı", "Kuyruk borusunun dış çapı.", "Pod'dan kuyruğa uzanan ince borunun çapı.", "Boruyu çapından ölçün."),
 "pos_mode": _h("Kesit konumu nasıl girilsin?", "Kanat kesitlerinin X konumunu iki yolla girebilirsiniz.",
     "1) Hücum kenarı kayması (offset): burun ucundan KÖK hücum kenarına tek mesafe + her kesitin kök hücum kenarına göre geriye kayması (XFLR5 'offset' sütunu). 2) T.E. uzaklığı: her kesitin firar kenarının burun ucuna uzaklığı.",
     "Elinizde XFLR5 gibi bir yazılımın tablosu varsa 1. yolu; metre ile ölçtüyseniz ikisi de uygundur. Modu değiştirince değerleriniz otomatik çevrilir."),
 "wing_le_x": _h("Burun ucu → kanat kökü hücum kenarı", "Burnun en ön noktasından kanat kök kordunun başlangıcına (hücum kenarına) olan mesafe.",
     "Gövde şekli ne olursa olsun kanadın uçağa göre nerede durduğunu tek sayıyla verir: burun ucundan kök kord hücum kenarına X mesafesi. Kuyruk kolu ve NP hesapları bunu kullanır.",
     "Uçağı yandan tutup burun ucundan kanadın gövdeyle birleştiği yerdeki hücum kenarına şerit metre ile ölçün.", "", "Silindirik veya kutu gövdede de aynı şekilde ölçülür."),
 "af_off": _h("LE kayması (offset)", "Bu kesitin hücum kenarı, kök hücum kenarından ne kadar geride.",
     "Kesit hücum kenarı X − kök hücum kenarı X. Kök için 0; ok yoksa tüm kesitlerde 0; geri okta pozitiftir (XFLR5 'offset').",
     "Üstten bakıp kök hücum kenarı ile o kesitin hücum kenarı arasındaki X farkını ölçün.", "", "Kök kesit için sorulmaz (0)."),
 "tail_type": _h("Kuyruk tipi", "Kuyruğunuzun düzeni; yalnız ilgili ölçüler sorulur ve çizim buna göre değişir.",
     "Klasik: yatay + dikey yüzey. T-kuyruk: yatay yüzey dikey kuyruğun ucunda. V-kuyruk: iki eğik yüzey (dihedral Γ) hem yatay hem dikey işi yapar. A-kuyruk: ters V (aşağı eğik). H-kuyruk: yatay yüzeyin uçlarında iki dikey kuyruk.",
     "Uçağınızdaki düzene göre seçin.", "", "V/A kuyrukta etkin yatay alan S·cos²Γ, etkin dikey alan S·sin²Γ alınır (Raymer/Sadraey yaklaşımı)."),
 "fin_y": _h("Dikey kuyruk Y konumu", "H-kuyrukta her dikey kuyruğun simetri düzleminden uzaklığı.", "İki dikey kuyruk simetrik yerleşir; her birinin orta çizgiden mesafesi.", "Yatay kuyruğun uçlarına yakın dikey kuyruk orta çizgisinden ölçün."),
 "v_panel": _h("Panel uzunluğu (eğim boyunca)", "V/A kuyruğun bir panelinin gövdeden uca eğim boyunca uzunluğu.", "Eğik panelin kökten uca gerçek uzunluğu (yarı açıklık, dihedral boyunca).", "Paneli eğim boyunca ölçün (izdüşüm değil). XFLR5'te kök-uç 'y' farkıdır ve açıklığın yarısıdır."),
 "v_c_root": _h("V/A kök kordu", "Gövdeye bağlandığı yerdeki kord.", "Panelin kökündeki kord uzunluğu.", "Kökte ölçün."),
 "v_c_tip": _h("V/A uç kordu", "Panel ucundaki kord.", "Panelin ucundaki kord uzunluğu.", "Uçta ölçün."),
 "v_root_le": _h("V/A kök hücum kenarı X", "Kök kordunun hücum kenarının burundan X uzaklığı.", "Panel kökünün hücum kenarı noktasının burun ucuna olan mesafesi.", "Burun ucundan ölçün. (XFLR5'te kanat kökü hücum kenarı + 'x' değeridir.)"),
 "v_tip_off": _h("V/A ok mesafesi", "Uç hücum kenarı kökten ne kadar geride.", "Uç hücum kenarı X − kök hücum kenarı X (XFLR5 'offset').", "İki hücum kenarı noktasının X farkı.", "", "Boş = 0."),
 "v_gamma": _h("Dihedral açısı Γ (°)", "V/A kuyruk panelinin yatayla yaptığı açı (pozitif sayı girin).", "Panelin yatay düzlemle açısı. V-kuyrukta yukarı, A-kuyrukta aşağı eğimlidir (tipi seçmeniz yeterli). Büyük Γ → daha fazla dikey (yaw) etki, daha az yatay (pitch) etki.",
     "Önden bakınca panelin yatayla açısı; XFLR5'te 'dihedral'.", "Çoğu V-kuyrukta 30–45°", "Pitch ve yaw alanı oranı: Γ = atan(√(S_V/S_H))."),
 "v_z": _h("V/A kök Z konumu", "Panel kökünün Z=0 düzleminden yüksekliği.", "V/A kuyruğun gövdeye bağlandığı yerin düşey konumu.", "Düşey ölçün (XFLR5 'z').", "", "Boş = 0."),
 "tail_cat": _h("Uçak kategorisi (ideal kuyruk hedefi)", "İdeal kuyruk büyüklüğünü hangi tipik hacim katsayısına göre bulalım?",
     "Mini İHA/RC: V_H 0.50, V_V 0.03. Planör: 0.50 / 0.02. Sport/ev yapımı: 0.50 / 0.04. Genel havacılık tek motor: 0.70 / 0.04 (Raymer tablosu; mini-İHA tasarımlarından).",
     "Uçağınıza en yakın kategoriyi seçin."),
 "tail_arm": _h("Kuyruk kolu (tail arm) l_t", "CG ile yatay kuyruğun ortalama ¼-kord noktası arasındaki yatay mesafe.",
     "MIT 16.01: 'ℓh ve ℓv kuyruk kolları, ağırlık merkezi (CG) ile yatay ve dikey kuyruk yüzeylerinin ortalama ¼-kord noktaları arasındaki mesafelerdir; bu ölçütler tahminidir, CG'yi tahmin edip kuyruk ¼-kord konumunu 'göz kararı' ölçmek kabul edilebilir.' Büyük kuyruk kolu = aynı stabilite için daha küçük kuyruk.",
     "Uygulama otomatik hesaplar: l_t = x_kuyruk,¼kord − x_CG. CG, Ağırlık ve Denge sekmesindeki ekipmandan gelir; ekipman girilmediyse geçici olarak kanat ¼ MAC noktası referans alınır.", "Hacim katsayıları V_H 0.30–0.60, V_V 0.02–0.05 (MIT 16.01)"),
 "tail_vh": _h("Yatay kuyruk hacim katsayısı V_H", "V_H = S_t·l_t/(S_w·MAC): kuyruğun pitch (boylamsal) etkinliği.",
     "Kuyruk alanı × kuyruk kolu / (kanat alanı × MAC). Büyüdükçe NP geriye gider (daha kararlı). Tipik: ev yapımı 0.5, genel havacılık 0.7, mini İHA 0.5; T-kuyrukta ~%5, hareketli (all-moving) kuyrukta %10–15 azaltılabilir.",
     "Uygulama otomatik hesaplar.", "0.35–0.8"),
 "tail_vv": _h("Dikey kuyruk hacim katsayısı V_V", "V_V = S_v·l_v/(S_w·b): kuyruğun yaw (yönsel) etkinliği.",
     "Dikey kuyruk alanı × kuyruk kolu / (kanat alanı × kanat açıklığı). Tipik: planör 0.02, mini İHA 0.03, ev yapımı/genel havacılık 0.04. Çok küçükse uçak kuyruk sallar, çok büyükse rüzgârda yönünü korumaya çalışır.",
     "Uygulama otomatik hesaplar (V/A kuyrukta S·sin²Γ kullanılır).", "0.02–0.06"),
})
HELP["nose_length"] = _h("Burun konisi uzunluğu (yalnız çizim)", "Fusiform/silindirik gövdede burnun yuvarlandığı bölümün uzunluğu.", "Burun ucundan gövdenin tam kalınlığa ulaştığı yere kadar. Yalnız çizimi etkiler; hesaplar için 'Burun ucu → kanat kökü hücum kenarı' kullanılır.", "Yan görünüşte burun ucundan gövde çizgisinin düzleştiği yere ölçün.", "", "Boş = düz (silindirik/kutu) veya genel oran (fusiform).")
HELP["tail_cone"]["what"] = "Gövdenin kuyruğa doğru daralmaya başladığı yerden kuyruk ucuna kadar X uzunluğu. Yalnız çizim; boş = daralma yok (silindirik/kutu)."
LABEL.update({"fus_type": "Gövde tipi", "fus_d": "Gövde çapı (D)", "pod_len": "Pod uzunluğu", "boom_d": "Kuyruk borusu çapı", "pos_mode": "Kesit konumu girişi",
              "wing_le_x": "Burun ucu → kök hücum kenarı", "af_off": "LE kayması (offset)", "tail_type": "Kuyruk tipi", "fin_y": "Dikey kuyruk Y konumu",
              "v_panel": "Panel uzunluğu (eğim boyunca)", "v_c_root": "Kök kordu", "v_c_tip": "Uç kordu", "v_root_le": "Kök hücum kenarı X", "v_tip_off": "Ok mesafesi (uç LE kayması)",
              "v_gamma": "Dihedral açısı Γ (°)", "v_z": "Kök Z konumu", "tail_cat": "Uçak kategorisi", "tail_arm": "Kuyruk kolu l_t", "tail_vh": "V_H", "tail_vv": "V_V",
              "tail_cone": "Arka konik bölüm uzunluğu"})


HELP_FUS.update({
 ("nose_length", "cyl"): _h("Burun yuvarlama uzunluğu (isteğe bağlı)", "Silindirik gövdenin ön ucunun yuvarlandığı bölümün uzunluğu; boş = düz burun.",
     "Silindirin ön kapağı düz değil de yarı-elips gibi yuvarlaksa, yuvarlamanın başladığı yerden burun ucuna olan X mesafesi. Yalnız çizimi etkiler (hesapları etkilemez).",
     "Yan görünüşte burun ucundan gövde çizgisinin düzleştiği (silindirin başladığı) yere ölçün. Burnunuz düzse boş bırakın.", "Çapın 0.3–1.0 katı", "Boş bırakırsanız burun düz çizilir."),
 ("tail_cone", "cyl"): _h("Kuyruk daralma uzunluğu (isteğe bağlı)", "Silindirin kuyruğa doğru daraldığı bölümün uzunluğu; boş = daralma yok.",
     "Gövde arkada konik daralıyorsa, daralmanın başladığı yerden kuyruk ucuna X uzunluğu. Yalnız çizim.", "Yan görünüşte daralmanın başladığı yerden kuyruk ucuna ölçün; daralma yoksa boş bırakın."),
 ("tail_h", "cyl"): _h("Kuyruk ucu çapı (isteğe bağlı)", "Silindirin en arka ucundaki çap.", "Kuyruk ucunda gövdenin çapı (daralma varsa). Yalnız çizim.", "Kuyruk ucunda çapı ölçün; boş = gövde çapı."),
 ("fuselage_height", "boom"): _h("Pod yüksekliği", "Kalın pod bölümünün yüksekliği.", "Pod'un en kalın yerindeki düşey boyu. Yalnız çizim.", "Pod kesitinde üstten alta ölçün."),
 ("fuselage_width", "boom"): _h("Pod genişliği", "Kalın pod bölümünün genişliği.", "Pod'un en geniş yerindeki yan boyu. Yalnız çizim.", "Pod kesitinde soldan sağa ölçün."),
})
