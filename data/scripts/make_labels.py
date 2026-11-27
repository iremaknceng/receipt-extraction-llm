"""Build ground-truth labels for the Turkish receipt set.

Labelling rules: data/etiketleme_kurallari.md
The label values below were drafted with AI assistance (Claude) and checked
manually by Person 5 against each photo (2026-11-27).

Usage (from the repository root):
    python data/scripts/make_labels.py
Output:
    data/turkish/labels.jsonl  ground truth read by the evaluation code
"""
import json
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent  # the data/ folder
OUT = DATA / "turkish"
SEED = 42
DEV_SIZE = 5

# id, company, company_aliases, address, date, total, difficulty, notes
LABELS = [
    ("TR001", "BABY GREEN GIDA REST.İŞLETMELERİ A.Ş.", ["BABY GREEN"], "ÜNALAN MAH.LİBADİYE CAD.NO/88 EMAAR AVM.ÜSKÜDAR/İSTANBUL", "2026-11-06", "595.00", "normal", "two-digit year on receipt (06/11/26)"),
    ("TR002", "CEF LEAP GIDA SANAYİ VE TİC. LİMİTED ŞİRKETİ", [], "MERKEZ MAH. EYÜP SULTAN CAD. NO 26/B", "2026-11-22", "850.00", "normal", "cash payment; no city in address"),
    ("TR003", "SOK MARKETLER T.A.S.", ["ŞOK MARKETLER"], "SINANAGA MAH. NEVSEHIRLI IBRAHIM PASA CAD. NO:7 FATIH/ISTANBUL", "2026-11-06", "440.00", "hard", "crumpled; discount line; store code 7102 excluded from address"),
    ("TR004", "HACI BELLİ HAC MALZEMELERİ", [], "ALİ KUŞÇU MAH. YAVUZ SELİM CD.OLCAY APT.NO:4 FATİH/İSTANBUL", "2026-11-24", "800.00", "normal", "owner name excluded from company"),
    ("TR005", "H&M HENNES & MAURITZ TEKSTIL LTD. ŞTİ", ["H&M HENNES & MAURITZ"], "ÖZDİLEK AVM ESENTEPE MAH. BÜYÜKDERE CAD. NO:İSTANBUL ŞİŞLİ 34394 İSTANBUL ŞİŞLİ 34394", "2026-11-25", "599.99", "normal", "address printed with repetition, kept as printed"),
    ("TR006", "CAFE LE JARDIN", [], "HASANPAŞA MH. DERİCİ ZEYNEL SK. NO:6/A KADIKÖY/İSTANBUL", "2026-11-23", "380.00", "normal", "last digit of year partly faded; owner name excluded"),
    ("TR007", "MY LİFE ACCESSORİES RİSA AKSESUAR BUJİTERİ KOZ.ÜRÜN TEKS.VE İNŞ.SAN.DIŞ TİC.LTD.ŞTİ", ["MY LİFE ACCESSORİES"], "CEVİZLİK MH.FAHRİ KORUTÜRK CD. NO:38/1 BAKIRKÖY/İST.", "2026-11-21", "200.00", "normal", "brand and legal name differ"),
    ("TR008", "MIGROS MİGROS TİCARET A.Ş.", ["MIGROS"], "MERKEZ MAH.KEMERBURGAZ CAD.EMEL SOK.NO:102 /A-B", "2026-11-26", "309.85", "trap", "two addresses: 'MERKEZ ADRESİ' (head office) excluded; branch name line excluded"),
    ("TR009", "QAAP GLOBAL TEKNOLOJİ LTD. ŞTİ", [], "OSMANAĞA MH. SÖĞÜTLÜÇEŞME CD. NO:31/A KADIKÖY/İSTANBUL", "2026-11-20", "150.00", "hard", "crumpled; last letter of company name misprinted"),
    ("TR010", "COFFEE NURİ", [], "CEVİZLİK MH.MOR SÜMBÜL SK. NO:24/B BAKIRKÖY/İSTANBUL", "2026-11-21", "275.00", "normal", "date with dashes; owner name excluded"),
    ("TR011", "BIM BIRLESIK MAGAZALAR A.S.", ["BİM"], "İÇERENKÖY MAH. KÜÇÜKBAKKALKÖY YOLU CAD. NO:47 A ATAŞEHİR / İSTANBUL", "2026-11-27", "1637.95", "hard", "low resolution; total on 'Odenecek KDV Dahil Tutar' line, written as 1,637.95"),
    ("TR012", "GAZİ ECZANESİ", [], "KAYIŞDAĞI CD. ALTINKAYNAK SK. NO:4.A ATAŞEHİR/İSTANBUL", "2026-11-27", "230.00", "normal", "pharmacist name excluded"),
    ("TR014", "ÖZKURUŞLAR GIDA SAN. VE TİC.A.Ş.", [], "İÇERENKÖY MH.KÜÇÜKBAKKALKÖY CD.NO:33/1 ATAŞEHİR / İSTANBUL", "2026-10-25", "277.45", "normal", ""),
    ("TR015", "KAYIŞDAĞI EKMEK FIRINI TİCARET LİMİTED ŞİRKETİ", ["KAYIŞDAĞI EKMEK FIRINI"], "KÜÇÜKBAKKALKÖY MAH. FEVZİPAŞA CAD.NO:44/A ATEŞEHİR İSTANBUL", "2026-11-23", "100.00", "normal", "date with dots; typo 'ATEŞEHİR' kept as printed"),
    ("TR016", "PANDORA JEWELRY MÜCEVHERAT A.S", ["PANDORA"], "KOCATEPE MAHALLESİ, ŞEHİR PARKI CAD. 12. SOK. ESKİ GÜN 34045 İSTANBUL", "2026-08-10", "3249.00", "trap", "low resolution, shadow; net amount 2.707,50 is a trap; address line cut at receipt edge"),
    ("TR017", "ELCA KOZMETİK LTD.ŞTİ.", [], "ESENTEPE MH. BÜYÜKDERE CD. DIŞ KAPI NO 185 NO 376 ŞİŞLİ/İSTANBUL", "2026-11-23", "1189.30", "normal", "thousands separator in total"),
    ("TR018", "TATLIKÖY AKKAR AMB.VE PAK.TAR.HAY. GIDA SAN.TİC.LTD.ŞTİ", ["TATLIKÖY"], "BOLLUCA MERKEZ MH. BATTALGAZİ CD. NO:8 ARNAVUTKÖY / İSTANBUL", "2026-10-17", "1600.17", "hard", "folded, blue light; phone and tax office lines excluded from address"),
    ("TR019", "STARBUCKS COFFEE SHAYA KAHVE SAN VE TİC. A.Ş.", ["STARBUCKS COFFEE"], "KEMERBURGAZ KAHVEALTI MEVKİİ GÖKTÜRK KÖYÜ İST CD NO:12 SİNASOS AVM MGZ NO:G-1 EYÜP/İST", "2026-10-26", "265.00", "hard", "blurry"),
    ("TR020", "ŞOK MARKETLER TİC.A.Ş", ["ŞOK MARKETLER"], "MAVİGÖL MH HESAP SK NO 16 ARNAVUTKÖY İSTANBUL", "2026-10-11", "429.90", "normal", "discount line with trailing minus; branch line '13413 ARNAVUTKÖY YEŞİLYALI' excluded"),
    ("TR021", "AREL GRUP KAFE RESTORAN VE REKLAM TİCARET LTD ŞTİ", [], "HİCRET MAH.ULUBAT HASAN CAD. NO:2/58 ARNAVUTKÖY/İSTANBUL", "2026-11-05", "370.00", "normal", "company name split over two lines"),
    ("TR022", "TARİHİ YENİKÖY BÖREKÇİSİ", [], "5. LEVENT MAH YAVUZ SELİM CAD NO.26N EYÜPSULTAN İSTANBUL", "2026-11-03", "290.00", "hard", "faded print; owner name excluded"),
    ("TR023", "AREL GRUP KAFE RESTORAN VE REKLAM TİCARET LTD ŞTİ", [], "HİCRET MAH.ULUBAT HASAN CAD. NO:2/58 ARNAVUTKÖY/İSTANBUL", "2026-11-05", "140.00", "hard", "crumpled; same business as TR021"),
]


def main():
    ids = [row[0] for row in LABELS]
    dev = set(random.Random(SEED).sample(ids, DEV_SIZE))
    with open(OUT / "labels.jsonl", "w", encoding="utf-8") as fh:
        for rid, company, aliases, address, date, total, difficulty, notes in LABELS:
            record = {"id": rid, "image": f"images/{rid}.jpg", "company": company,
                      "company_aliases": aliases, "address": address, "date": date, "total": total,
                      "split": "dev" if rid in dev else "test", "difficulty": difficulty, "notes": notes}
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Labels written : {len(ids)}  (dev={len(dev)}, test={len(ids) - len(dev)})")
    print(f"Dev receipts   : {sorted(dev)}")


if __name__ == "__main__":
    main()
