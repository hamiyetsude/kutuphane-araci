"""Veri katmanı ve CLI testleri: bozuk satır atlama, hatalı dosya, JSON çıktısı."""

import json
from datetime import date
from pathlib import Path

import pytest

from kutuphane.cli import main
from kutuphane.menu import menu_calistir
from kutuphane.veri import Kutuphane, VeriHatasi, oduncleri_oku, uyeleri_oku

BUGUN = date(2026, 12, 4)


def _yaz(klasor: Path, ad: str, icerik: str) -> Path:
    """Geçici klasöre CSV dosyası yazar ve yolunu döndürür."""
    yol = klasor / ad
    yol.write_text(icerik, encoding="utf-8")
    return yol


def test_bozuk_odunc_satirlari_atlanir(tmp_path: Path) -> None:
    yol = _yaz(
        tmp_path,
        "odunc.csv",
        "uye_id,kitap_id,alis_tarihi,iade_tarihi\n"
        "U01,K01,2026-11-01,\n"          # geçerli
        "U01,K02,2026-13-01,\n"          # hatalı tarih
        ",K01,2026-11-01,\n"             # boş alan
        "U01,K01,2026-11-20,2026-11-01\n"  # iade < alış
        "U01,K01,2027-01-01,\n"          # gelecek tarih
        "U09,K01,2026-11-01,\n",         # bilinmeyen üye
    )
    sonuc = oduncleri_oku(yol, BUGUN, uye_idleri={"U01"}, kitap_idleri={"K01", "K02"})
    assert len(sonuc.kayitlar) == 1
    assert sonuc.atlanan_sayisi == 5


def test_dosya_yoksa_veri_hatasi(tmp_path: Path) -> None:
    with pytest.raises(VeriHatasi, match="bulunamadı"):
        uyeleri_oku(tmp_path / "olmayan.csv")


def test_baslik_yanlissa_veri_hatasi(tmp_path: Path) -> None:
    yol = _yaz(tmp_path, "uyeler.csv", "id,isim\nU01,Ayşe\n")
    with pytest.raises(VeriHatasi, match="başlık"):
        uyeleri_oku(yol)


def test_cli_json_raporu(tmp_path: Path) -> None:
    hedef = tmp_path / "rapor.json"
    kod = main(["--json", str(hedef), "--bugun", "2026-12-04"])
    assert kod == 0
    rapor = json.loads(hedef.read_text(encoding="utf-8"))
    assert rapor["ozet"]["geciken_sayisi"] == 3
    assert rapor["ozet"]["atlanan_satir_sayisi"] == 8
    assert {"uye_id": "U01", "uye": "Ayşe Yılmaz", "ceza_tl": "47.50"} in rapor["uye_cezalari"]


def test_cli_veri_klasoru_yoksa_cokmez(tmp_path: Path) -> None:
    assert main(["--gecikenler", "--veri", str(tmp_path / "yok")]) == 1


def test_menu_cikis_ve_gecersiz_secim() -> None:
    girdiler = iter(["9", "0"])
    ciktilar: list[str] = []
    menu_calistir(Kutuphane({}, {}, [], []), BUGUN, lambda _: next(girdiler), ciktilar.append)
    assert any("Geçersiz" in c for c in ciktilar)
    assert ciktilar[-1] == "Güle güle!"
