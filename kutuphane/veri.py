"""Veri katmanı: CSV dosyalarını okur, bozuk satırları temizler, JSON yazar."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Generic, TypeVar

from kutuphane.model import Kitap, Odunc, Uye

UYE_BASLIK: list[str] = ["uye_id", "ad_soyad"]
KITAP_BASLIK: list[str] = ["kitap_id", "ad", "yazar"]
ODUNC_BASLIK: list[str] = ["uye_id", "kitap_id", "alis_tarihi", "iade_tarihi"]

T = TypeVar("T")


class VeriHatasi(Exception):
    """Dosya yok, okunamıyor ya da başlığı yanlış olduğunda fırlatılır."""


@dataclass
class OkumaSonucu(Generic[T]):
    """Bir CSV okumasının sonucu: geçerli kayıtlar ve atlanan satır bilgisi."""

    kayitlar: list[T] = field(default_factory=list)
    atlananlar: list[str] = field(default_factory=list)

    @property
    def atlanan_sayisi(self) -> int:
        """Kaç bozuk satırın atlandığı."""
        return len(self.atlananlar)


def tarih_coz(metin: str) -> date:
    """'YYYY-AA-GG' biçimindeki metni date'e çevirir; hatalıysa ValueError."""
    try:
        return date.fromisoformat(metin.strip())
    except ValueError as hata:
        raise ValueError(f"hatalı tarih '{metin}' (YYYY-AA-GG olmalı)") from hata


def _satirlari_oku(yol: Path, beklenen_baslik: list[str]) -> list[dict[str, str]]:
    """CSV'yi okuyup satırları sözlük listesi olarak döndürür; başlığı denetler."""
    try:
        with yol.open(encoding="utf-8-sig", newline="") as dosya:
            okuyucu = csv.DictReader(dosya)
            baslik = [ad.strip() for ad in (okuyucu.fieldnames or [])]
            if baslik != beklenen_baslik:
                raise VeriHatasi(
                    f"{yol.name}: başlık hatalı. Beklenen: {','.join(beklenen_baslik)} "
                    f"| Bulunan: {','.join(baslik) or '(boş)'}"
                )
            okuyucu.fieldnames = baslik
            return list(okuyucu)
    except FileNotFoundError as hata:
        raise VeriHatasi(f"Dosya bulunamadı: {yol}") from hata
    except (OSError, UnicodeDecodeError, csv.Error) as hata:
        raise VeriHatasi(f"{yol.name} okunamadı: {hata}") from hata


def _alanlari_al(satir: dict[str, str | None], alanlar: list[str]) -> list[str]:
    """İstenen alanları kırpılmış olarak döndürür; boş/eksik alan varsa ValueError."""
    degerler = []
    for alan in alanlar:
        deger = (satir.get(alan) or "").strip()
        if not deger:
            raise ValueError(f"'{alan}' alanı boş")
        degerler.append(deger)
    return degerler


def uyeleri_oku(yol: Path) -> OkumaSonucu[Uye]:
    """uyeler.csv dosyasını okur; bozuk veya tekrarlı satırları atlar."""
    sonuc: OkumaSonucu[Uye] = OkumaSonucu()
    gorulen: set[str] = set()
    for no, satir in enumerate(_satirlari_oku(yol, UYE_BASLIK), start=2):
        try:
            uye_id, ad_soyad = _alanlari_al(satir, UYE_BASLIK)
            if uye_id in gorulen:
                raise ValueError(f"tekrarlı üye no '{uye_id}'")
        except ValueError as hata:
            sonuc.atlananlar.append(f"{yol.name} satır {no}: {hata}")
            continue
        gorulen.add(uye_id)
        sonuc.kayitlar.append(Uye(uye_id, ad_soyad))
    return sonuc


def kitaplari_oku(yol: Path) -> OkumaSonucu[Kitap]:
    """kitaplar.csv dosyasını okur; bozuk veya tekrarlı satırları atlar."""
    sonuc: OkumaSonucu[Kitap] = OkumaSonucu()
    gorulen: set[str] = set()
    for no, satir in enumerate(_satirlari_oku(yol, KITAP_BASLIK), start=2):
        try:
            kitap_id, ad, yazar = _alanlari_al(satir, KITAP_BASLIK)
            if kitap_id in gorulen:
                raise ValueError(f"tekrarlı kitap no '{kitap_id}'")
        except ValueError as hata:
            sonuc.atlananlar.append(f"{yol.name} satır {no}: {hata}")
            continue
        gorulen.add(kitap_id)
        sonuc.kayitlar.append(Kitap(kitap_id, ad, yazar))
    return sonuc


def oduncleri_oku(
    yol: Path,
    bugun: date,
    uye_idleri: set[str] | None = None,
    kitap_idleri: set[str] | None = None,
) -> OkumaSonucu[Odunc]:
    """odunc.csv dosyasını okur ve şu satırları ATLAR:

    boş zorunlu alan, hatalı tarih, iade < alış, gelecekteki alış tarihi,
    bilinmeyen üye/kitap numarası. `iade_tarihi` boş bırakılabilir.
    """
    sonuc: OkumaSonucu[Odunc] = OkumaSonucu()
    for no, satir in enumerate(_satirlari_oku(yol, ODUNC_BASLIK), start=2):
        try:
            uye_id, kitap_id, alis_metni = _alanlari_al(satir, ODUNC_BASLIK[:3])
            alis = tarih_coz(alis_metni)
            iade_metni = (satir.get("iade_tarihi") or "").strip()
            iade = tarih_coz(iade_metni) if iade_metni else None
            if alis > bugun:
                raise ValueError(f"alış tarihi ({alis}) gelecekte")
            if iade is not None and iade < alis:
                raise ValueError("iade tarihi alış tarihinden önce")
            if uye_idleri is not None and uye_id not in uye_idleri:
                raise ValueError(f"bilinmeyen üye '{uye_id}'")
            if kitap_idleri is not None and kitap_id not in kitap_idleri:
                raise ValueError(f"bilinmeyen kitap '{kitap_id}'")
        except ValueError as hata:
            sonuc.atlananlar.append(f"{yol.name} satır {no}: {hata}")
            continue
        sonuc.kayitlar.append(Odunc(uye_id, kitap_id, alis, iade))
    return sonuc


@dataclass
class Kutuphane:
    """Okunmuş ve temizlenmiş tüm veriyi bir arada tutar."""

    uyeler: dict[str, Uye]
    kitaplar: dict[str, Kitap]
    oduncler: list[Odunc]
    atlananlar: list[str]


def kutuphane_yukle(klasor: Path, bugun: date) -> Kutuphane:
    """Klasördeki üç CSV'yi okuyup Kutuphane nesnesi döndürür."""
    uyeler = uyeleri_oku(klasor / "uyeler.csv")
    kitaplar = kitaplari_oku(klasor / "kitaplar.csv")
    uye_sozluk = {uye.uye_id: uye for uye in uyeler.kayitlar}
    kitap_sozluk = {kitap.kitap_id: kitap for kitap in kitaplar.kayitlar}
    oduncler = oduncleri_oku(
        klasor / "odunc.csv", bugun, set(uye_sozluk), set(kitap_sozluk)
    )
    return Kutuphane(
        uyeler=uye_sozluk,
        kitaplar=kitap_sozluk,
        oduncler=oduncler.kayitlar,
        atlananlar=uyeler.atlananlar + kitaplar.atlananlar + oduncler.atlananlar,
    )


def json_yaz(veri: dict[str, Any], yol: Path) -> None:
    """Sözlüğü UTF-8 ve okunaklı (girintili) JSON olarak dosyaya yazar."""
    try:
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as hata:
        raise VeriHatasi(f"JSON yazılamadı ({yol}): {hata}") from hata
