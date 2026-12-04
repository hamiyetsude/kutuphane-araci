"""Çekirdek saf fonksiyonların testleri: gecikme, ceza, arama."""

from datetime import date
from decimal import Decimal

import pytest

from kutuphane.cekirdek import (
    ceza_hesapla,
    gecikenler,
    gecikme_gunu,
    kitap_ara,
    uye_toplam_ceza,
)
from kutuphane.model import Kitap, Odunc

ALIS = date(2026, 11, 1)


@pytest.mark.parametrize(
    ("bugun", "beklenen"),
    [
        (date(2026, 11, 1), 0),   # aynı gün
        (date(2026, 11, 15), 0),  # tam 14 gün: sınırda, gecikme yok
        (date(2026, 11, 16), 1),  # 15. gün: 1 gün gecikme
        (date(2026, 12, 4), 19),  # 33 gün - 14 = 19
    ],
)
def test_gecikme_gunu(bugun: date, beklenen: int) -> None:
    assert gecikme_gunu(ALIS, bugun) == beklenen


@pytest.mark.parametrize(
    ("gecikme", "beklenen"),
    [(0, Decimal("0.00")), (1, Decimal("2.50")), (19, Decimal("47.50")), (3, Decimal("7.50"))],
)
def test_ceza_hesapla(gecikme: int, beklenen: Decimal) -> None:
    sonuc = ceza_hesapla(gecikme)
    assert sonuc == beklenen
    assert isinstance(sonuc, Decimal)
    assert sonuc.as_tuple().exponent == -2  # her zaman 2 ondalık


def test_gecikme_bugun_alistan_once_ise_hata() -> None:
    with pytest.raises(ValueError):
        gecikme_gunu(date(2026, 11, 10), date(2026, 11, 1))


def test_negatif_gecikmeye_ceza_hata() -> None:
    with pytest.raises(ValueError, match="negatif"):
        ceza_hesapla(-1)


def test_gecikenler_iade_edilenleri_almaz_ve_sirali() -> None:
    bugun = date(2026, 12, 4)
    oduncler = [
        Odunc("U01", "K01", date(2026, 11, 1)),                       # 19 gün
        Odunc("U02", "K02", date(2026, 10, 1), date(2026, 11, 1)),    # iade edilmiş
        Odunc("U03", "K03", date(2026, 11, 10)),                      # 10 gün
        Odunc("U04", "K04", date(2026, 11, 30)),                      # gecikme yok
    ]
    sonuc = gecikenler(oduncler, bugun)
    assert [(o.uye_id, gun) for o, gun in sonuc] == [("U01", 19), ("U03", 10)]


def test_uye_toplam_ceza_iade_edilen_gecikmeyi_de_sayar() -> None:
    bugun = date(2026, 12, 4)
    oduncler = [
        Odunc("U01", "K01", date(2026, 11, 1)),                     # 47.50
        Odunc("U01", "K02", date(2026, 10, 1), date(2026, 10, 20)),  # 19-14=5 gün → 12.50
        Odunc("U02", "K03", date(2026, 11, 1)),                     # başka üye
    ]
    assert uye_toplam_ceza(oduncler, "U01", bugun) == Decimal("60.00")


@pytest.mark.parametrize(
    ("aranan", "beklenen_idler"),
    [("suç", ["K01"]), ("SABAHATTİN", ["K02"]), ("ince", ["K03"]), ("yok-boyle-kitap", [])],
)
def test_kitap_ara(aranan: str, beklenen_idler: list[str]) -> None:
    kitaplar = [
        Kitap("K01", "Suç ve Ceza", "Fyodor Dostoyevski"),
        Kitap("K02", "Kürk Mantolu Madonna", "Sabahattin Ali"),
        Kitap("K03", "İnce Memed", "Yaşar Kemal"),
    ]
    assert [k.kitap_id for k in kitap_ara(kitaplar, aranan)] == beklenen_idler


def test_bos_arama_hata() -> None:
    with pytest.raises(ValueError):
        kitap_ara([], "   ")
