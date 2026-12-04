"""Menü katmanı: kullanıcıyla etkileşimli döngü (seç → işlem → tekrar)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from pathlib import Path

from kutuphane.cekirdek import kitap_ara
from kutuphane.rapor import arama_metni, ceza_metni, gecikenler_metni, rapor_sozlugu
from kutuphane.veri import Kutuphane, VeriHatasi, json_yaz

MENU_METNI = """
===== KÜTÜPHANE YÖNETİM ARACI =====
1) Geciken kitapları listele
2) Üye cezası sorgula
3) Kitap ara (ad / yazar)
4) Üyeleri listele
5) JSON rapor yaz
0) Çıkış"""


def menu_calistir(
    kutuphane: Kutuphane,
    bugun: date,
    girdi: Callable[[str], str] = input,
    yaz: Callable[[str], None] = print,
) -> None:
    """Menüyü kullanıcı '0' seçene kadar döndürür.

    `girdi` ve `yaz` parametreleri testlerde sahte giriş/çıkış vermek içindir.
    """
    while True:
        yaz(MENU_METNI)
        try:
            secim = girdi("Seçiminiz: ").strip()
        except (EOFError, KeyboardInterrupt):
            yaz("\nÇıkılıyor.")
            return

        if secim == "0":
            yaz("Güle güle!")
            return
        if secim == "1":
            yaz(gecikenler_metni(kutuphane, bugun))
        elif secim == "2":
            uye_id = girdi("Üye no (ör. U01): ").strip().upper()
            uye = kutuphane.uyeler.get(uye_id)
            yaz(ceza_metni(kutuphane, uye, bugun) if uye else f"'{uye_id}' numaralı üye yok.")
        elif secim == "3":
            aranan = girdi("Aranacak metin: ")
            try:
                yaz(arama_metni(kitap_ara(list(kutuphane.kitaplar.values()), aranan), aranan))
            except ValueError as hata:
                yaz(f"Hata: {hata}")
        elif secim == "4":
            yaz("\n".join(str(uye) for uye in kutuphane.uyeler.values()) or "Üye yok.")
        elif secim == "5":
            yol = Path(girdi("Dosya adı [rapor.json]: ").strip() or "rapor.json")
            try:
                json_yaz(rapor_sozlugu(kutuphane, bugun), yol)
                yaz(f"Rapor yazıldı: {yol}")
            except VeriHatasi as hata:
                yaz(f"Hata: {hata}")
        else:
            yaz("Geçersiz seçim, 0-5 arası bir sayı girin.")
