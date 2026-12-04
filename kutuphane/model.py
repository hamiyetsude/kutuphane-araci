"""Model katmanı: Uye, Kitap ve Odunc sınıfları."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from kutuphane.cekirdek import ceza_hesapla, gecikme_gunu, turkce_kucuk


@dataclass(frozen=True)
class Uye:
    """Kütüphane üyesi."""

    uye_id: str
    ad_soyad: str

    def __str__(self) -> str:
        """Üyeyi 'U01 - Ad Soyad' biçiminde gösterir."""
        return f"{self.uye_id} - {self.ad_soyad}"


@dataclass(frozen=True)
class Kitap:
    """Kütüphanedeki bir kitap."""

    kitap_id: str
    ad: str
    yazar: str

    def eslesir_mi(self, aranan: str) -> bool:
        """Aranan metin kitap adında veya yazarında geçiyor mu?"""
        aranan = turkce_kucuk(aranan.strip())
        return aranan in turkce_kucuk(self.ad) or aranan in turkce_kucuk(self.yazar)

    def __str__(self) -> str:
        """Kitabı 'K01 - Ad (Yazar)' biçiminde gösterir."""
        return f"{self.kitap_id} - {self.ad} ({self.yazar})"


@dataclass(frozen=True)
class Odunc:
    """Bir üyenin bir kitabı ödünç alma kaydı."""

    uye_id: str
    kitap_id: str
    alis_tarihi: date
    iade_tarihi: date | None = None

    @property
    def iade_edildi(self) -> bool:
        """Kitap iade edildiyse True."""
        return self.iade_tarihi is not None

    def bitis_tarihi(self, bugun: date) -> date:
        """Gecikme hesabında kullanılacak tarih: iade edildiyse iade günü, yoksa bugün."""
        return self.iade_tarihi if self.iade_tarihi is not None else bugun

    def gecikme_gunu(self, bugun: date) -> int:
        """Bu ödüncün gecikme günü."""
        return gecikme_gunu(self.alis_tarihi, self.bitis_tarihi(bugun))

    def ceza(self, bugun: date) -> Decimal:
        """Bu ödüncün TL cezası (Decimal)."""
        return ceza_hesapla(self.gecikme_gunu(bugun))
