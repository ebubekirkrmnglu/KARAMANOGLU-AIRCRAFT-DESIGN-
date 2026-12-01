"""Mekanik sekmesi: üstüne gelince kısa ipucu (TIPS) ve tıklayınca ayrıntılı açıklama (HTML). Birimler SI."""
TIPS = {
    "wl": "Kanat yüklemesi W/S = kütle ÷ kanat alanı (kg/m²). Tıklayınca ayrıntılı açıklama açılır.",
    "stall": "Stall hızı: uçağın havada kalabildiği en düşük hız (m/s). V = √(2·m·g / (ρ·S·CLmax)).",
    "rf": "Rezerv faktörü (RF) = izin verilen gerilme ÷ oluşan gerilme. RF ≥ 1 güvenli, < 1 kırılma riski.",
    "target": "İsteğe bağlı: ulaşmak istediğiniz kanat yüklemesi (kg/m²). Girerseniz gerekli alan veya kütle hesaplanır.",
    "clmax": "CLmax: kanadın en fazla üretebildiği kaldırma katsayısı. Stall hızını belirler. Bilmiyorsanız 1.0–1.3 (düz plaka ince profil) makul bir başlangıçtır.",
    "scen": "Uçuş senaryosu seçince yük faktörü n otomatik dolar. Kanat, bu senaryodaki kaldırma kuvvetini taşıyabilmeli.",
    "n": "Yük faktörü n: kanadın taşıyacağı kaldırma, uçak ağırlığının kaç katı. n = 4 ise kanat 4·m·g taşır.",
    "sf": "Güvenlik katsayısı: malzeme dayanımının kaç kat altında kalınacağı. Belirsizlikler (imalat, yorulma) için 1.5 tipiktir.",
    "tubes": "Lonjeron boruları: her satır, merkezden iki yarı kanada simetrik uzanan bir boru (adet kadar paralel).",
    "count": "Adet: aynı özellikte yan yana paralel borunun sayısı.",
    "od": "Dış çap (m). Örn. 12 mm = 0.012 m, 16 mm = 0.016 m.",
    "wall": "Et kalınlığı (m). Örn. 1 mm = 0.001 m. Dış yarıçaptan küçük olmalı.",
    "mat": "Malzeme seçince E ve σ_u otomatik dolar; kendi değerlerinizi de yazabilirsiniz.",
    "E": "Elastisite (Young) modülü, GPa. Boru ne kadar sert: büyük E = az eğilme.",
    "su": "Kopma/akma dayanımı σ_u, MPa. Bu gerilmede malzeme hasar görür.",
    "y0": "Borunun başladığı konum (m): uçak merkez çizgisinden yarı açıklık boyunca ölçülür. Boru merkezden geçiyorsa 0.",
    "y1": "Borunun bittiği konum (m), merkezden ölçülür. Yarı açıklık = açıklık / 2. Örn. 2 m açıklıkta uca kadar uzanan boru için 1.0.",
}

WL_HTML = """<h3>Kanat yüklemesi (W/S, wing loading)</h3>
<p><b>Tanım:</b> kanadın her metrekaresine düşen kütle: <code>W/S = kütle [kg] ÷ kanat alanı [m²]</code> (birim: kg/m²). Ağırlık olarak ifade etmek isterseniz <code>m·g/S</code> [N/m²] (1 kg/m² = 9.81 N/m²).
Kütle ve alan, diğer sekmelerdeki ekipman tablosundan ve kanat ölçülerinden otomatik alınır.</p>
<h4>Neden önemli?</h4><ul>
<li><b>Stall hızı:</b> V<sub>s</sub> = √(2·(W/S)·g / (ρ·CL<sub>max</sub>)). Yük arttıkça uçak hızlı uçmak zorunda kalır; kalkış-iniş mesafesi uzar.</li>
<li><b>Rüzgâr ve türbülans:</b> yüksek yük rüzgâra dayanıklı ve oturaklı uçar; düşük yük hafif ve yavaştır ama savrulur.</li>
<li><b>Manevra:</b> düşük yük = dar dönüş, iyi tırmanış; yüksek yük = yüksek hız, ama geniş dönüş ve sert iniş.</li></ul>
<h4>Betimleyici bantlar (kg/m², kaba rehber)</h4>
<table border="1" cellpadding="3" style="border-collapse:collapse"><tr><th>Bant</th><th>Aralık</th><th>Yorum</th></tr>
<tr><td>Düşük</td><td>&lt; 2.5</td><td>yavaş, hafif model; rüzgârda savrulur</td></tr><tr><td>Orta</td><td>2.5–4</td><td>kolay kalkış-iniş, dengeli</td></tr>
<tr><td>Yüksek</td><td>4–7.5</td><td>yüksek seyir hızı, rüzgâra dayanıklı; stall hızı yüksek</td></tr><tr><td>Çok yüksek</td><td>7.5–13</td><td>çok hızlı model; uzun pist</td></tr></table>
<p>Bu bantlar kesin sınır değil, pratikten gelen kaba bir sınıflamadır. Hedef bir değer yazarsanız, uygulama o değer için gerekli kanat alanını ve kütleyi hesaplar.</p>
<h4>Alan mı, kütle mi?</h4><p>Yük çok yüksekse: <b>kanat alanını büyütmek</b> (yavaşlar; sürükleme ve yapı kütlesi artar) veya <b>kütleyi azaltmak</b> (batarya, yük).</p>"""

STALL_HTML = """<h3>Stall hızı</h3><p><code>V<sub>s</sub> = √( 2·m·g / (ρ · S · CL<sub>max</sub>) )</code> (ρ = 1.225 kg/m³, deniz seviyesi). CL<sub>max</sub>'ı siz girersiniz (bilmiyorsanız 1.2 kullanılır ve bu açıkça yazılır).
Güvenli yaklaşma hızı genelde 1.3·V<sub>s</sub>'dir.</p>"""

TARGET_HTML = """<h3>Hedef kanat yüklemesi</h3><p>İsteğe bağlı bir hedeftir (kg/m²). Örneğin 3 kg/m² yazarsanız: mevcut kütle için gerekli kanat alanı <code>S = m / hedef</code>, mevcut alan için izinli kütle <code>m = hedef · S</code> hesaplanır ve öneri olarak yazılır.</p>"""
CLMAX_HTML = """<h3>CLmax</h3><p>Kanadın üretebileceği en büyük kaldırma katsayısıdır; bundan sonra akım ayrılır ve uçak stall eder. Düz plaka/ince profilde yaklaşık 1.0–1.2, kalın ve bombeli profilde 1.4–1.7, flaplı kanatta daha yüksek olabilir.
Yanlış CLmax, stall hızını yanlış verir; bilmiyorsanız temkinli (küçük) bir değer girin.</p>"""
SCEN_HTML = """<h3>Uçuş senaryosu ve yük faktörü n</h3><p>n, kanadın uçuş sırasında taşıdığı kaldırmanın ağırlığa oranıdır. Düz uçuşta n = 1; türbülansta ve sert çekişte kanat ağırlığın birkaç katını taşır.</p>
<ul><li>Düz uçuş: n = 1</li><li>Hafif türbülans: n ≈ 2</li><li>Normal RC uçuşu, dönüş ve çekiş: n ≈ 4</li><li>Sert akrobasi / ani çekiş: n ≈ 6 veya üstü</li></ul>
<p>Seçtiğiniz n büyüdükçe kök eğilme momenti <code>M = n·m·g·b/(3π)</code> orantılı artar. Bu seçimler genel mühendislik pratiğidir; sizin uçuş şeklinize göre n'yi elle de yazabilirsiniz.</p>"""
SF_HTML = """<h3>Güvenlik katsayısı (SF)</h3><p>Hesaplanan gerilmeyi SF kadar büyüterek karşılaştırırız: <code>RF = (σ<sub>u</sub> / σ) / SF</code>. İmalat hataları, yorulma ve ölçü belirsizliği için 1.5 tipiktir; tek seferlik/test uçuşlarında 1.25, insan taşıyan yapılarda daha yüksek kullanılır.</p>"""
TUBES_HTML = """<h3>Lonjeron boruları</h3><p>Her satır, uçak merkez çizgisinden başlayıp <b>her iki yarı kanada simetrik</b> uzanan tek bir boru türünü anlatır. Örneğin 2 m açıklıkta uçtan uca giden Ø16 mm boru: başlangıç y₀ = 0, bitiş y₁ = 1.0 m.
Yarı boy çalışan Ø12 mm boru: y₀ = 0, y₁ = 0.5 m.</p>
<ul><li><b>Adet:</b> paralel aynı borunun sayısı.</li><li><b>Dış çap, et kalınlığı:</b> metre (12 mm = 0.012 m).</li><li><b>E (GPa), σ<sub>u</sub> (MPa):</b> malzemeyi seçince dolar, elle değiştirebilirsiniz.</li>
<li><b>y₀, y₁:</b> merkezden ölçülen başlangıç/bitiş (m). Yarı açıklık = açıklık/2.</li></ul>
<p><b>Hesap:</b> kökte eğilme momenti <code>M = n·m·g·b/(3π)</code> (eliptik yük). Aynı kesitteki borular aynı eğriliği paylaşır; yük EI payına göre bölünür. Gerilme σ = E·κ·c, RF = (σ<sub>u</sub>/σ)/SF.
Hiçbir borunun örtmediği yerde moment varsa uyarı verilir. <b>Sınırlar:</b> burulma, yerel burkulma, bağlantılar, kabuk katkısı ve titreşim (flutter) hesaba katılmaz — ön boyutlandırmadır; uçuştan önce yük testi yapın.</p>"""
STRENGTH_HTML = TUBES_HTML
