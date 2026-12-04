"""Veri katmanı testleri: bozuk satır atlama, eksik dosya, yanlış başlık."""

from datetime import date
from pathlib import Path

import pytest

from kutuphane.veri import VeriHatasi, oduncleri_oku, tarih_coz, uyeleri_oku

BUGUN = date(2026, 12, 4)


def _yaz(klasor: Path, ad: str, icerik: str) -> Path:
    """Geçici klasöre CSV dosyası yazar ve yolunu döndürür."""
    yol = klasor / ad
    yol.write_text(icerik, encoding="utf-8")
    return yol


def test_bozuk_odunc_satirlari_atlanir(tmp_path: Path) -> None:
    """Hatalı satırlar çökmeden atlanır, sadece geçerli satır okunur."""
    yol = _yaz(
        tmp_path,
        "odunc.csv",
        "uye_id,kitap_id,alis_tarihi,iade_tarihi\n"
        "U01,K01,2026-11-01,\n"            # geçerli
        "U01,K02,2026-13-01,\n"            # hatalı tarih
        ",K01,2026-11-01,\n"               # boş alan
        "U01,K01,2026-11-20,2026-11-01\n"  # iade < alış
        "U01,K01,2027-01-01,\n"            # gelecek tarih
        "U09,K01,2026-11-01,\n",           # bilinmeyen üye
    )
    sonuc = oduncleri_oku(yol, BUGUN, uye_idleri={"U01"}, kitap_idleri={"K01", "K02"})
    assert len(sonuc.kayitlar) == 1
    assert sonuc.atlanan_sayisi == 5


def test_tekrarli_uye_atlanir(tmp_path: Path) -> None:
    """Aynı üye numarası ikinci kez gelirse o satır atlanır."""
    yol = _yaz(tmp_path, "uyeler.csv", "uye_id,ad_soyad\nU01,Ayşe\nU01,Başka Biri\n")
    sonuc = uyeleri_oku(yol)
    assert [u.ad_soyad for u in sonuc.kayitlar] == ["Ayşe"]
    assert sonuc.atlanan_sayisi == 1


def test_dosya_yoksa_veri_hatasi(tmp_path: Path) -> None:
    """Olmayan dosya için çökme yerine anlamlı VeriHatasi fırlatılır."""
    with pytest.raises(VeriHatasi, match="bulunamadı"):
        uyeleri_oku(tmp_path / "olmayan.csv")


def test_baslik_yanlissa_veri_hatasi(tmp_path: Path) -> None:
    """Başlık satırı beklenenden farklıysa VeriHatasi fırlatılır."""
    yol = _yaz(tmp_path, "uyeler.csv", "id,isim\nU01,Ayşe\n")
    with pytest.raises(VeriHatasi, match="başlık"):
        uyeleri_oku(yol)


@pytest.mark.parametrize("metin", ["2026-13-01", "dun", "04.12.2026", ""])
def test_hatali_tarih_valueerror(metin: str) -> None:
    """YYYY-AA-GG olmayan tarih metinleri Türkçe mesajlı ValueError verir."""
    with pytest.raises(ValueError, match="hatalı tarih"):
        tarih_coz(metin)
