"""Teknosa'da model adina gore urun kodu arar.

Kurulum:  pip install playwright
          python -m playwright install chromium
Calistir: python teknosa_urun_kodu.py
"""
import csv
import re
from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright

SITE = "https://www.teknosa.com"
EN_FAZLA = 15  # model basina acilacak urun sayisi


def sade(metin):
    """Kucuk harfe cevirir, Turkce karakterleri sadelestirir, kelimelere boler."""
    tablo = str.maketrans("çğıİöşüÇĞÖŞÜ", "cgiiosucgosu")
    return re.findall(r"[a-z0-9]+", metin.translate(tablo).lower())


def ara(sayfa, model):
    sayfa.goto(f"{SITE}/arama/?s={quote_plus(model)}", wait_until="domcontentloaded")
    sayfa.wait_for_timeout(4000)
    linkler = sayfa.eval_on_selector_all("a[href*='-p-']", "els => els.map(e => e.href)")

    adaylar = {}
    for link in linkler:
        temiz = link.split("?")[0]
        eslesme = re.search(r"/([^/]+)-p-(\d+)$", temiz)
        if eslesme and set(sade(model)) <= set(sade(eslesme.group(1))):
            adaylar[eslesme.group(2)] = temiz

    sonuclar = []
    for kod, link in list(adaylar.items())[:EN_FAZLA]:
        sayfa.goto(link, wait_until="domcontentloaded")
        sayfa.wait_for_timeout(1500)
        metin = sayfa.inner_text("body")
        bulunan = re.search(r"Ürün Kodu:\s*(\d+(?:\s*/\s*\d+)?)", metin)
        baslik = sayfa.locator("h1").first
        ad = baslik.inner_text().strip() if baslik.count() else link
        sonuclar.append((model, ad, bulunan.group(1) if bulunan else kod, link))
    return sonuclar


def main():
    with sync_playwright() as p:
        tarayici = p.chromium.launch(headless=False)
        sayfa = tarayici.new_page(locale="tr-TR")
        while True:
            model = input("\nModel adi (cikmak icin bos birakin): ").strip()
            if not model:
                break
            try:
                sonuclar = ara(sayfa, model)
            except Exception as hata:
                print("Arama basarisiz:", hata)
                continue
            if not sonuclar:
                print("Eslesen urun bulunamadi.")
                continue
            for _, ad, kod, _ in sonuclar:
                print(f"{kod:28} {ad}")
            with open("urun_kodlari.csv", "a", newline="", encoding="utf-8-sig") as dosya:
                yazici = csv.writer(dosya, delimiter=";")
                if dosya.tell() == 0:
                    yazici.writerow(["Aranan model", "Urun adi", "Urun kodu", "Link"])
                yazici.writerows(sonuclar)
        tarayici.close()


if __name__ == "__main__":
    main()
