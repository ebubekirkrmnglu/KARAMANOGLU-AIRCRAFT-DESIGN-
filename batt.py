"""Batarya / uçuş süresi hesabı (saf fonksiyon, SI dışı yalnız kullanıcı dostu mAh ve A)."""
from __future__ import annotations


def flight_time(mah: float, loads: list[tuple[str, float]], usable: float = 0.8, sf: float = 1.2, volt: float | None = None) -> dict:
    """mah: etiket kapasitesi; loads: (ad, ortalama akım A); usable: kullanılabilir kapasite oranı (0–1); sf: güvenlik faktörü (≥1).
    Süre (saat) = kapasite (Ah) / toplam akım (A).  Güvenli süre = kapasite·usable / (akım·sf)."""
    if mah is None or mah <= 0: raise ValueError("Batarya kapasitesi (mAh) girilmeli ve 0'dan büyük olmalı")
    if not (0 < usable <= 1): raise ValueError("Kullanılabilir kapasite % 0–100 arasında olmalı")
    if sf < 1: raise ValueError("Güvenlik faktörü 1'den küçük olamaz")
    if any(a < 0 for _, a in loads): raise ValueError("Akım negatif olamaz")
    I = sum(a for _, a in loads)
    if I <= 0: raise ValueError("Toplam akım 0 — en az bir akım değeri girilmeli")
    C = mah / 1000.0
    t_ideal, t_usable = C / I, C * usable / I
    return dict(I=I, C_ah=C, t_ideal_min=t_ideal * 60, t_usable_min=t_usable * 60, t_safe_min=t_usable / sf * 60, c_rate=I / C,
                wh=None if not volt else C * volt, share=[(n, a, 100 * a / I) for n, a in loads])
