"""Komut satırı arayüzü (argparse). `python -m kutuphane --help` ile seçenekleri görün."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from kutuphane.cekirdek import kitap_ara
from kutuphane.menu import menu_calistir
from kutuphane.rapor import (
    arama_metni,
    atlananlar_metni,
    ceza_metni,
    gecikenler_metni,
    rapor_sozlugu,
)
from kutuphane.veri import VeriHatasi, json_yaz, kutuphane_yukle, tarih_coz

VARSAYILAN_VERI = Path(__file__).resolve().parent.parent / "veri"


def _tarih_argumani(metin: str) -> date:
    """argparse için 'YYYY-AA-GG' tarih dönüştürücüsü."""
    try:
        return tarih_coz(metin)
    except ValueError as hata:
        raise argparse.ArgumentTypeError(f"tarih YYYY-AA-GG olmalı: '{metin}'") from hata


def arguman_ayristirici() -> argparse.ArgumentParser:
    """Programın komut satırı seçeneklerini tanımlar."""
    ayristirici = argparse.ArgumentParser(
        prog="python -m kutuphane",
        description="Kütüphane Yönetim Aracı. Seçenek verilmezse menülü mod açılır.",
    )
    islem = ayristirici.add_mutually_exclusive_group()
    islem.add_argument("--gecikenler", action="store_true", help="geciken kitapları listele")
    islem.add_argument("--ceza", metavar="UYE_ID", help="üyenin toplam cezasını göster (ör. U01)")
    islem.add_argument("--json", metavar="DOSYA", type=Path, help="tam raporu JSON'a yaz")
    islem.add_argument("--ara", metavar="METIN", help="kitap adı/yazarına göre ara (serbest ek)")
    ayristirici.add_argument(
        "--veri", type=Path, default=VARSAYILAN_VERI, help="CSV klasörü (varsayılan: ./veri)"
    )
    ayristirici.add_argument(
        "--bugun", type=_tarih_argumani, default=None, help="hesap tarihi YYYY-AA-GG (varsayılan: bugün)"
    )
    ayristirici.add_argument(
        "--ayrinti", action="store_true", help="atlanan bozuk satırları tek tek göster"
    )
    return ayristirici


def main(argv: list[str] | None = None) -> int:
    """Programı çalıştırır; işletim sistemine dönüş kodu verir (0 = başarılı)."""
    args = arguman_ayristirici().parse_args(argv)
    bugun: date = args.bugun or date.today()

    try:
        kutuphane = kutuphane_yukle(args.veri, bugun)
    except VeriHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1

    uyari = atlananlar_metni(kutuphane.atlananlar, args.ayrinti)
    if uyari:
        print(uyari, file=sys.stderr)

    if args.gecikenler:
        print(gecikenler_metni(kutuphane, bugun))
    elif args.ceza:
        uye = kutuphane.uyeler.get(args.ceza.strip().upper())
        if uye is None:
            print(f"HATA: '{args.ceza}' numaralı üye bulunamadı.", file=sys.stderr)
            return 1
        print(ceza_metni(kutuphane, uye, bugun))
    elif args.json:
        try:
            json_yaz(rapor_sozlugu(kutuphane, bugun), args.json)
        except VeriHatasi as hata:
            print(f"HATA: {hata}", file=sys.stderr)
            return 1
        print(f"Rapor yazıldı: {args.json}")
    elif args.ara is not None:
        try:
            print(arama_metni(kitap_ara(list(kutuphane.kitaplar.values()), args.ara), args.ara))
        except ValueError as hata:
            print(f"HATA: {hata}", file=sys.stderr)
            return 1
    else:
        menu_calistir(kutuphane, bugun)
    return 0
