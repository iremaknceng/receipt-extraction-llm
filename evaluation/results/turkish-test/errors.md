# Errors (wrong fields per receipt)

Use one of these as the failure example in the report (Limitations).


## OCR+LLM: 11 of 17 receipts have at least one wrong field

### TR019  (company, address, date)
_hard blurry_
- **company** — expected: `STARBUCKS COFFEE SHAYA KAHVE SAN VE TİC. A.Ş.` — got: `ShaYa Kahve San VE Tic A.$`
- **address** — expected: `KEMERBURGAZ KAHVEALTI MEVKİİ GÖKTÜRK KÖYÜ İST CD NO:12 SİNASOS AVM MGZ NO:G-1 EYÜP/İST` — got: `GÖK TÜPK KöYüj iST CD No: 12 Sinasos AvN HG2 no:G- 1 EYÜP/HST`
- **date** — expected: `2026-10-26` — got: `2020-10-26`

### TR002  (company, address)
_normal cash payment; no city in address_
- **company** — expected: `CEF LEAP GIDA SANAYİ VE TİC. LİMİTED ŞİRKETİ` — got: `CEF LEAP GIDA SANAYİ VE MERKEZ TİC . MAH . LİMİTED ŞİRKETİ`
- **address** — expected: `MERKEZ MAH. EYÜP SULTAN CAD. NO 26/B` — got: `TİC . MAH . LİMİTED ŞİRKETİ EYÜP SULTAN CAD NO 26/B KAĞITHANE`

### TR010  (address, total)
_normal date with dashes; owner name excluded_
- **address** — expected: `CEVİZLİK MH.MOR SÜMBÜL SK. NO:24/B BAKIRKÖY/İSTANBUL` — got: `CEVİZL tK Vh Vok Suvbul SK No; 24/B BaktRkoY/tSTAHBUL`
- **total** — expected: `275.00` — got: `4275.0`

### TR014  (address, date)
_normal _
- **address** — expected: `İÇERENKÖY MH.KÜÇÜKBAKKALKÖY CD.NO:33/1 ATAŞEHİR / İSTANBUL` — got: `İçerznköy Mh KüicikbakkaIköy Cd.No:33/1 78/ #tasehir / iSTANBUL`
- **date** — expected: `2026-10-25` — got: `2025-10-25`

### TR003  (address)
_hard crumpled; discount line; store code 7102 excluded from address_
- **address** — expected: `SINANAGA MAH. NEVSEHIRLI IBRAHIM PASA CAD. NO:7 FATIH/ISTANBUL` — got: `AGRI MAHI PASA CAD 7102-SINANAGA ANADOLU`

### TR007  (company)
_normal brand and legal name differ_
- **company** — expected: `MY LİFE ACCESSORİES RİSA AKSESUAR BUJİTERİ KOZ.ÜRÜN TEKS.VE İNŞ.SAN.DIŞ TİC.LTD.ŞTİ` — got: `RİSA AKSESUAR BUJİTERİ KOZ , ÜRÜN TEKS. VE İNŞ. SAN.DIS TİCLTD. ŞTİ`

### TR011  (address)
_hard low resolution; total on 'Odenecek KDV Dahil Tutar' line, written as 1,637.95_
- **address** — expected: `İÇERENKÖY MAH. KÜÇÜKBAKKALKÖY YOLU CAD. NO:47 A ATAŞEHİR / İSTANBUL` — got: `Kucukbakkalkoy Polat Cad BIH No:47 A Atasehir / Istanbul`

### TR012  (company)
_normal pharmacist name excluded_
- **company** — expected: `GAZİ ECZANESİ` — got: `null`

### TR016  (date)
_trap low resolution, shadow; net amount 2.707,50 is a trap; address line cut at receipt edge_
- **date** — expected: `2026-08-10` — got: `2026-06-10`

### TR017  (address)
_normal thousands separator in total_
- **address** — expected: `ESENTEPE MH. BÜYÜKDERE CD. DIŞ KAPI NO 185 NO 376 ŞİŞLİ/İSTANBUL` — got: `ESENTEPE MH DİŞ Kapt No 185 No 376 BUYUJKDERE 8 { ŞtgltoasZSMBUL 1`

### TR018  (company)
_hard folded, blue light; phone and tax office lines excluded from address_
- **company** — expected: `TATLIKÖY AKKAR AMB.VE PAK.TAR.HAY. GIDA SAN.TİC.LTD.ŞTİ` — got: `AKKAR GIDA AMB SAN. ve PAK. TIC,D LTD.ST`


## VLM: 4 of 17 receipts have at least one wrong field

### TR002  (address)
_normal cash payment; no city in address_
- **address** — expected: `MERKEZ MAH. EYÜP SULTAN CAD. NO 26/B` — got: `MERKEZ MAH. EYÜP SULTAN CAD. NO 26/B KAĞITHANE V.D.`

### TR005  (address)
_normal address printed with repetition, kept as printed_
- **address** — expected: `ÖZDİLEK AVM ESENTEPE MAH. BÜYÜKDERE CAD. NO:İSTANBUL ŞİŞLİ 34394 İSTANBUL ŞİŞLİ 34394` — got: `Esentepe Mah. Büyükdere Cad. No:İstanbul Şişli 34394`

### TR006  (date)
_normal last digit of year partly faded; owner name excluded_
- **date** — expected: `2026-11-23` — got: `2020-11-23`

### TR018  (company)
_hard folded, blue light; phone and tax office lines excluded from address_
- **company** — expected: `TATLIKÖY AKKAR AMB.VE PAK.TAR.HAY. GIDA SAN.TİC.LTD.ŞTİ` — got: `AKKAR AMB. ve PAK. TAR. HAY. GIDA SAN. TIC. LTD. STI`
