"""Arayüz testleri: komut satırı (CLI) ve menülü mod."""

import json
from datetime import date
from pathlib import Path

import pytest

from kutuphane.cli import main
from kutuphane.menu import menu_calistir
from kutuphane.veri import Kutuphane

BUGUN = date(2026, 12, 4)


def test_cli_json_raporu(tmp_path: Path) -> None:
    """--json örnek veriden doğru özet ve Decimal metin tutarlı rapor yazar."""
    hedef = tmp_path / "rapor.json"
    kod = main(["--json", str(hedef), "--bugun", "2026-12-04"])
    assert kod == 0
    rapor = json.loads(hedef.read_text(encoding="utf-8"))
    assert rapor["ozet"]["geciken_sayisi"] == 3
    assert rapor["ozet"]["atlanan_satir_sayisi"] == 8
    assert rapor["ozet"]["toplam_ceza_tl"] == "180.00"
    assert {"uye_id": "U01", "uye": "Ayşe Yılmaz", "ceza_tl": "47.50"} in rapor["uye_cezalari"]


def test_cli_ceza_komutu(capsys: pytest.CaptureFixture[str]) -> None:
    """--ceza U01 üyenin toplam cezasını ekrana yazar (küçük harf de kabul edilir)."""
    assert main(["--ceza", "u01", "--bugun", "2026-12-04"]) == 0
    assert "TOPLAM CEZA: 47,50 TL" in capsys.readouterr().out


def test_cli_bilinmeyen_uye_hata_kodu() -> None:
    """Olmayan üye sorgulanınca program çökmez, 1 koduyla döner."""
    assert main(["--ceza", "U77", "--bugun", "2026-12-04"]) == 1


def test_cli_veri_klasoru_yoksa_cokmez(tmp_path: Path) -> None:
    """CSV klasörü yoksa program çökmez, 1 koduyla döner."""
    assert main(["--gecikenler", "--veri", str(tmp_path / "yok")]) == 1


def test_menu_cikis_ve_gecersiz_secim() -> None:
    """Menü geçersiz seçimde uyarır ve '0' ile döngüden çıkar."""
    girdiler = iter(["9", "0"])
    ciktilar: list[str] = []
    menu_calistir(Kutuphane({}, {}, [], []), BUGUN, lambda _: next(girdiler), ciktilar.append)
    assert any("Geçersiz" in c for c in ciktilar)
    assert ciktilar[-1] == "Güle güle!"
