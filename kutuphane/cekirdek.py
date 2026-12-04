"""Çekirdek iş mantığı: gecikme ve ceza hesabı.

Bu modüldeki fonksiyonlar SAF fonksiyonlardır: dosya okumaz, ekrana
basmaz, sadece girdilerinden çıktı üretir. Bu yüzden kolayca test edilir.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # sadece tip denetimi için; çalışma anında döngüsel import olmaz
    from kutuphane.model import Kitap, Odunc

GUN_LIMITI: int = 14
GUNLUK_CEZA: Decimal = Decimal("2.50")
KURUS: Decimal = Decimal("0.01")


def gecikme_gunu(alis: date, bugun: date, limit: int = GUN_LIMITI) -> int:
    """Gecikme gününü döndürür: max(0, (bugun - alis) - limit).

    `bugun`, alış tarihinden önce olamaz; limit negatif olamaz.
    """
    if limit < 0:
        raise ValueError("Gün limiti negatif olamaz.")
    if bugun < alis:
        raise ValueError(f"Bugün ({bugun}) alış tarihinden ({alis}) önce olamaz.")
    return max(0, (bugun - alis).days - limit)


def ceza_hesapla(gecikme: int, gunluk: Decimal = GUNLUK_CEZA) -> Decimal:
    """Gecikme gününe göre TL cezayı Decimal olarak (2 ondalık) döndürür."""
    if gecikme < 0:
        raise ValueError("Gecikme günü negatif olamaz.")
    return (Decimal(gecikme) * gunluk).quantize(KURUS, rounding=ROUND_HALF_UP)


def gecikenler(oduncler: list[Odunc], bugun: date) -> list[tuple[Odunc, int]]:
    """Henüz iade edilmemiş ve gecikmiş ödünçleri (ödünç, gün) olarak döndürür.

    Liste en çok gecikenden en aza doğru sıralıdır.
    """
    sonuc = [
        (odunc, odunc.gecikme_gunu(bugun))
        for odunc in oduncler
        if not odunc.iade_edildi and odunc.gecikme_gunu(bugun) > 0
    ]
    return sorted(sonuc, key=lambda cift: cift[1], reverse=True)


def uye_toplam_ceza(oduncler: list[Odunc], uye_id: str, bugun: date) -> Decimal:
    """Bir üyenin tüm ödünçlerinden (iade edilmiş olanlar dahil) doğan toplam ceza."""
    toplam = sum(
        (odunc.ceza(bugun) for odunc in oduncler if odunc.uye_id == uye_id),
        start=Decimal("0.00"),
    )
    return toplam.quantize(KURUS)


def kitap_ara(kitaplar: list[Kitap], aranan: str) -> list[Kitap]:
    """SERBEST EK: Kitap adı veya yazarında `aranan` geçen kitapları döndürür.

    Arama büyük/küçük harfe duyarsızdır ve Türkçe karakterleri doğru işler.
    """
    if not aranan.strip():
        raise ValueError("Arama metni boş olamaz.")
    return [kitap for kitap in kitaplar if kitap.eslesir_mi(aranan)]


def turkce_kucuk(metin: str) -> str:
    """Türkçe'ye uygun küçük harfe çevirir (I→ı, İ→i)."""
    return metin.replace("I", "ı").replace("İ", "i").lower()
