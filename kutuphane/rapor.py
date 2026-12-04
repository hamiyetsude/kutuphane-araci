"""Rapor katmanı: verilerden metin ve JSON'a uygun sözlük raporları üretir.

Bu modül ekrana basmaz; sadece metin/sözlük döndürür. Basma işi menü ve CLI'dadır.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from kutuphane.cekirdek import GUN_LIMITI, GUNLUK_CEZA, gecikenler, uye_toplam_ceza
from kutuphane.model import Kitap, Uye
from kutuphane.veri import Kutuphane


def tl(tutar: Decimal) -> str:
    """Decimal tutarı '47,50 TL' biçiminde gösterir."""
    return f"{tutar:.2f} TL".replace(".", ",")


def _uye_adi(kutuphane: Kutuphane, uye_id: str) -> str:
    """Üye no'dan ad-soyad döndürür (bulunamazsa no'nun kendisi)."""
    uye = kutuphane.uyeler.get(uye_id)
    return uye.ad_soyad if uye else uye_id


def _kitap_adi(kutuphane: Kutuphane, kitap_id: str) -> str:
    """Kitap no'dan kitap adını döndürür (bulunamazsa no'nun kendisi)."""
    kitap = kutuphane.kitaplar.get(kitap_id)
    return kitap.ad if kitap else kitap_id


def gecikenler_metni(kutuphane: Kutuphane, bugun: date) -> str:
    """İade edilmemiş ve gecikmiş kitapların tablo halinde metni."""
    liste = gecikenler(kutuphane.oduncler, bugun)
    if not liste:
        return f"{bugun} itibarıyla geciken kitap yok."
    satirlar = [
        f"Geciken kitaplar ({bugun}, limit {GUN_LIMITI} gün):",
        f"{'Üye':<22}{'Kitap':<28}{'Alış':<12}{'Gecikme':>8}{'Ceza':>12}",
        "-" * 82,
    ]
    for odunc, gun in liste:
        satirlar.append(
            f"{_uye_adi(kutuphane, odunc.uye_id)[:21]:<22}"
            f"{_kitap_adi(kutuphane, odunc.kitap_id)[:27]:<28}"
            f"{odunc.alis_tarihi.isoformat():<12}"
            f"{gun:>5} gün"
            f"{tl(odunc.ceza(bugun)):>12}"
        )
    return "\n".join(satirlar)


def ceza_metni(kutuphane: Kutuphane, uye: Uye, bugun: date) -> str:
    """Bir üyenin ödünç bazında ceza dökümü ve toplamı."""
    oduncler = [o for o in kutuphane.oduncler if o.uye_id == uye.uye_id]
    satirlar = [f"Üye: {uye}  ({bugun})"]
    if not oduncler:
        satirlar.append("  Bu üyenin ödünç kaydı yok.")
    for odunc in oduncler:
        durum = f"iade: {odunc.iade_tarihi}" if odunc.iade_edildi else "elinde"
        satirlar.append(
            f"  {_kitap_adi(kutuphane, odunc.kitap_id):<28} alış: {odunc.alis_tarihi}"
            f"  ({durum})  gecikme: {odunc.gecikme_gunu(bugun)} gün"
            f"  ceza: {tl(odunc.ceza(bugun))}"
        )
    toplam = uye_toplam_ceza(kutuphane.oduncler, uye.uye_id, bugun)
    satirlar.append(f"  TOPLAM CEZA: {tl(toplam)}")
    return "\n".join(satirlar)


def arama_metni(sonuclar: list[Kitap], aranan: str) -> str:
    """Kitap arama sonuçlarının metni."""
    if not sonuclar:
        return f"'{aranan}' için kitap bulunamadı."
    return "\n".join([f"'{aranan}' için {len(sonuclar)} sonuç:"] + [f"  {k}" for k in sonuclar])


def atlananlar_metni(atlananlar: list[str], ayrintili: bool = False) -> str:
    """Okuma sırasında atlanan bozuk satırların özeti (istenirse tek tek dökümü)."""
    if not atlananlar:
        return ""
    ozet = f"Uyarı: {len(atlananlar)} bozuk satır atlandı."
    if not ayrintili:
        return ozet + " (Ayrıntı için --ayrinti)"
    return "\n".join([ozet] + [f"  - {a}" for a in atlananlar])


def rapor_sozlugu(kutuphane: Kutuphane, bugun: date) -> dict[str, Any]:
    """JSON'a yazılacak tam raporu sözlük olarak üretir. Para birimi metin (str) tutulur."""
    uye_cezalari = {
        uye_id: uye_toplam_ceza(kutuphane.oduncler, uye_id, bugun) for uye_id in kutuphane.uyeler
    }
    return {
        "tarih": bugun.isoformat(),
        "kurallar": {"gun_limiti": GUN_LIMITI, "gunluk_ceza_tl": str(GUNLUK_CEZA)},
        "ozet": {
            "uye_sayisi": len(kutuphane.uyeler),
            "kitap_sayisi": len(kutuphane.kitaplar),
            "odunc_sayisi": len(kutuphane.oduncler),
            "geciken_sayisi": len(gecikenler(kutuphane.oduncler, bugun)),
            "toplam_ceza_tl": str(sum(uye_cezalari.values(), start=Decimal("0.00"))),
            "atlanan_satir_sayisi": len(kutuphane.atlananlar),
        },
        "gecikenler": [
            {
                "uye_id": odunc.uye_id,
                "uye": _uye_adi(kutuphane, odunc.uye_id),
                "kitap_id": odunc.kitap_id,
                "kitap": _kitap_adi(kutuphane, odunc.kitap_id),
                "alis_tarihi": odunc.alis_tarihi.isoformat(),
                "gecikme_gunu": gun,
                "ceza_tl": str(odunc.ceza(bugun)),
            }
            for odunc, gun in gecikenler(kutuphane.oduncler, bugun)
        ],
        "uye_cezalari": [
            {"uye_id": uye_id, "uye": _uye_adi(kutuphane, uye_id), "ceza_tl": str(tutar)}
            for uye_id, tutar in uye_cezalari.items()
            if tutar > 0
        ],
        "atlanan_satirlar": kutuphane.atlananlar,
    }
