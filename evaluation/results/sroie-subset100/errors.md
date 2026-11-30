# Errors (wrong fields per receipt)

Use one of these as the failure example in the report (Limitations).


## OCR+LLM: 41 of 100 receipts have at least one wrong field

### X51005433548  (company, address, total)
- **company** — expected: `PASAR MINI JIN SENG` — got: `null`
- **address** — expected: `379, JALAN PERMAS SATU, BANDAR BARU PERMAS JAYA 81750 PLENTONG, JOHOR.` — got: `379 , JALAN PERMAS SATU BAMDAR BARU PERMAS JaYA PASAR Kini JIN SeNG 61750 PLENTONG`
- **total** — expected: `33.80` — got: `76.2`

### X51005715455  (company, address, date)
- **company** — expected: `99 SPEED MART S/B` — got: `97 SPEED MaPt S/b (519537-Y)`
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1330 JLN KENANGA` — got: `L0T PvT Zei1, JALAN ANesa, TAxAv @ERYELEY 4{150 KLANG, SEL ANgmR`
- **date** — expected: `2018-03-26` — got: `2019-03-26`

### X51005757292  (company, address, total)
- **company** — expected: `MR. D.I.Y. (M) SDN BHD` — got: `D.I.Y. (M) SDN BHD`
- **address** — expected: `LOT 1851-A & 1851-B, JALAN KPB 6, KAWASAN PERINDUSTRIAN BALAKONG, 43300 SERI KEMBANGAN, SELANGOR` — got: `LOT 1851-A Kawasan PERINDUSTRIAN BALAKONG & 1851-B Jalan KPB 6 43300 SERI KEMBANGAN SELANGOR`
- **total** — expected: `6.60` — got: `56.0`

### X51006857137  (address, date, total)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1056-UPTOWN` — got: `Lot P T: 2811, Jalax ANGse, TAmAN BERXELEY 41150 KLANG, SELANGOR`
- **date** — expected: `2017-08-14` — got: `2014-08-17`
- **total** — expected: `3.30` — got: `7.3`

### X51007103610  (company, address, date)
- **company** — expected: `MR. D.I.Y. (M) SDN BHD` — got: `Kpb (M) Sdn Bhd`
- **address** — expected: `LOT 1851-A & 1851-B, JALAN KPB 6, KAWASAN PERINDUSTRIAN BALAKONG, 43300 SERI KEMBANGAN, SELANGOR` — got: `BALAKONG SELANGOR`
- **date** — expected: `2018-04-14` — got: `null`

### X51007339638  (company, address, date)
- **company** — expected: `AIK HUAT HARDWARE ENTERPRISE (SETIA ALAM) SDN BHD` — got: `PIK Huat HARDWARE ERTERPRISE AlAH) SPN Bad`
- **address** — expected: `NO. 17-G, JALAN SETIA INDAH (X) U13/X, SETIA ALAM, SEKSYEN U13, 40170 SHAH ALAM,` — got: `Ko. 17-6, JaLAn SEtIA Inrak SEKSYEN Uizix, SETIA ALax`
- **date** — expected: `2017-09-22` — got: `2017-08-22`

### X51005361908  (company, address)
- **company** — expected: `TEO HENG STATIONERY & BOOKS` — got: `TED HENG STLTILMEHY & BDDKS`
- **address** — expected: `NO. 53, JALAN BESAR, 45600 BATANG BERJUNTAI SELANGOR DARUL EHSAN` — got: `No. 53; JALAN BESAR; 45600 BATANG; SELAŇGŎR HARUL FHSAN`

### X51005587261  (address, date)
- **address** — expected: `LOT PT 5121, PER. KLANG, SEK. 27 40000 SHAH ALAM, SELANGOR` — got: `LOT PT 5121 40000' shah Alam, ' seiangor Per Klang _ Sek - 27`
- **date** — expected: `2017-03-23` — got: `2017-03-25`

### X51005724623  (company, address)
- **company** — expected: `KEDA PAPAN YEW CHJAN` — got: `null`
- **address** — expected: `LOT 276 JALAN BANTING 800 DEN SELANGOR.` — got: `LOT 276 JAI AN BANTING BOÖ DEN( SELANGOR`

### X51005745298  (address, date)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1317-TRILLIUM SG BESI` — got: `Lot PT. 2811, Jalan Anesa, Taman Berkeley, 41150 Klang, Selangor`
- **date** — expected: `2018-03-31` — got: `null`

### X51005746204  (address, date)
- **address** — expected: `NO.49, JALAN DLNARG U3/G, SUBANG PERDANA, 40150 SHAH ALAM, SELANGOR D.E.` — got: `N0.49, Jalat Dlıar6 UJG Sıb ıg Perdaıa, 40150 si3 8 bm 8Bıgor D.E.`
- **date** — expected: `2018-03-27` — got: `2018-01-27`

### X51005764031  (company, address)
- **company** — expected: `SUPER SEVEN CASH & CARRY SDN BHD` — got: `SUPER SEVEH Cas4 & CARRY SbN 3HD`
- **address** — expected: `NO. 1 JALAN EURO 1 OFF JALAN BATU TIGA SUNGAI BULOH SEKSYEN U3 SHAH ALAM, 40150` — got: `No 1 Jalan Euro 1 Surgai Bu'atı Seksyen U3 Shah 41am,40150 Off Jalan Batu Tiga`

### X51006328937  (company, address)
- **company** — expected: `OLIVE9 PHARMACY SDN BHD` — got: `XIVE9 FHaRKAC? SDN BHD`
- **address** — expected: `69 JALAN NOVA U5/N, SEKSYEN U5 SUBANG BE` — got: `69 JALAN Njva Usn #KSIEN VS SUBANG BE`

### X51006387931  (date, total)
- **date** — expected: `2017-04-30` — got: `2017-03-03`
- **total** — expected: `3.00` — got: `9.0`

### X51006389894  (company, date)
- **company** — expected: `KING'S CONFECTIONERY S/B` — got: `KING'5 CONFECTIONERY S/b 273500-0 (JJ)`
- **date** — expected: `2017-10-10` — got: `2027-10-10`

### X51006414512  (company, address)
- **company** — expected: `BHPETROL PERMAS JAYA 2` — got: `BHPetı ro`
- **address** — expected: `LOT PTD 101051 JALAN PERMAS 10/10 81750 MASAI, JOHOR` — got: `Permas Jaya 2 Lot PTD 101051 Jalan Permas 10/10 81750 Masai Johor`

### X51006414728  (company, address)
- **company** — expected: `FOODELICO SDN. BHD.` — got: `Ja Ian Foode] ico Sdn , Lot ZGlo, . PEji Paman Universit Puisentaa Bhd .`
- **address** — expected: `LOT LG10, AEON TAMAN UNIVERSITI SHOPPING CENTER, NO. 4, JALAN PENDIDIKAN, TAMAN UNIVERSITI 81300 SKUDAI, JOHOR` — got: `taman oniversiti, 81300 Skudai_ Johor`

### X51006438346  (address, total)
- **address** — expected: `JALAN BIDARA, TAMAN BIDARA, SELAYANG 68100, BATU CAVES, SELANGOR` — got: `68100 Jalan Bidara Batu 'taves, Taman Bidara, Selangor Selayang`
- **total** — expected: `95.48` — got: `955.48`

### X51006554841  (company, address)
- **company** — expected: `NSK TRADE CITY-SELAYANG` — got: `SK TRADE CITY-SELAYANG (626478-P)`
- **address** — expected: `LOT 4674 & 4675 SELAYANG BATU 8 JALAN IPOH 68100 BATU CAVES` — got: `Wisma Yaf Tieh (Taq) LT 4674 & 4275 Selayang Baru Jalan Ipoh 68100 Batu Caves`

### X51006619567  (address, date)
- **address** — expected: `NO.8,JALAN LANG KUNING, KEPONG BARU, 52100 KUALA LUMPUR` — got: `NO G,JALAN LANG KUNING, KEPONGBARII, 32100 KUALA LUMPTIR`
- **date** — expected: `2016-02-02` — got: `null`

### X51005230605  (company)
- **company** — expected: `PETRON BKT LANJAN SB` — got: `PETROH BKT LANJAN SB ALSERKAM ENTERPRISE`

### X51005337867  (total)
- **total** — expected: `30.25` — got: `30.24`

### X51005433556  (company)
- **company** — expected: `YHM AEON TEBRAU CITY` — got: `null`

### X51005444044  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1572-TMN BKT PANDAN` — got: `Lot P.T. 2811, JALAN ANGKASA, TAMAN BERKELEY 41150 KLANG, SELANGOR`

### X51005577191  (address)
- **address** — expected: `NO. 42, JALAN PBS 14/11, TAMAN PERINDUSTRIAN BUKIT SERDANG, 43300 SERI KEMBANGAN, SELANGOR` — got: `42 JALAN PBS 14/11 43300 SERI KEMBANGAN SELANGOR`

### X51005745213  (address)
- **address** — expected: `NO.52, JALAN BULAN U5/BT, BANDAR PINGGLRAN SUBANG, SUNGAL BULOH, 40150 SHAH ALAM, SEL.` — got: `No.52, Jalai} Bulan USBT , Bangar Plngglran Subang Sunga Buloh, 40150 Shali Alzin , sel.`

### X51005746203  (address)
- **address** — expected: `NO. 1 JALAN EURO 1 OFF JALAN BATU TIGA SUNGAI BULOH SEKSYEN U3 SHAH ALAM, 40150` — got: `NC 1 Jalan Euro 1 Sunıgai Bulah Seksyen U3 Shah A7am, 40150 Off Jalan Batu Tiga`

### X51005757233  (address)
- **address** — expected: `G31 & G32, GRD FLR, IOI MALL BANDAR PUCHONG JAYA` — got: `631 & 632, 2nd Flr, 161 Jalan Tun Sambanthan Kuching Jaya`

### X51006008092  (date)
- **date** — expected: `2018-03-06` — got: `2018-03-08`

### X51006401853  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1299-SUBANG PERMAI` — got: `Lot F.T. 2811,7ALAN Angsa, TAHAN BERKELEY, 41150 KLANG, SELANGOR`

### X51006619346  (company)
- **company** — expected: `MR. D.I.Y. (M) SDN BHD` — got: `null`

### X51006619507  (address)
- **address** — expected: `NO.3, JALAN SS21/39,47400 PETALING JAYA SELANGOR` — got: `Level 6 Bangunan TH, Damansara Uptowng No. 3 , Jalan 8S21/39,47400 Petal ıng Jaya Selangor`

### X51006619564  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1605-TMN SRI BINTANG` — got: `Lot P.T. 2811, JALAN Pnesi, Taman Berkeley, 41150 Klang, SELANGOR`

### X51006828199  (total)
- **total** — expected: `36.96` — got: `36.95`

### X51006828201  (company)
- **company** — expected: `THE COFFEE BEAN & TEA LEAF (M) SDN. BHD.` — got: `TEA LEAF (M) SDN BHD`

### X51007103687  (company)
- **company** — expected: `MR. D.I.Y. (M) SDN BHD` — got: `HR D ,I .Y. (M) SdN BhD`

### X51007339122  (company)
- **company** — expected: `SANYU STATIONERY SHOP` — got: `SANYU SUPPLY SDN BHD`

### X51007339159  (company)
- **company** — expected: `SANYU STATIONERY SHOP` — got: `SANYU SUPPLY SDN BHD`

### X51007339160  (company)
- **company** — expected: `SANYU STATIONERY SHOP` — got: `SANYU SUPPLY SDN BHD`

### X51007339163  (company)
- **company** — expected: `SANYU STATIONERY SHOP` — got: `SANYU SUPPLY SDN BHD`

### X51007846403  (address)
- **address** — expected: `NO.33,JALAN SELADANG TAMAN ABAD, 80250 JOHOR BAHRU, JOHOR ,MALAYSIA.` — got: `GF-803B No.33 JaIan SeJadang Taman Abad , 80250 Johor Bahru, Johor ,Ma Jays ia`


## VLM: 13 of 100 receipts have at least one wrong field

### X51006828199  (date, total)
- **date** — expected: `2017-10-12` — got: `2017-12-10`
- **total** — expected: `36.96` — got: `36.95`

### X51005433556  (company)
- **company** — expected: `YHM AEON TEBRAU CITY` — got: `null`

### X51005444044  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1572-TMN BKT PANDAN` — got: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR`

### X51005715455  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1330 JLN KENANGA` — got: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERVELEY, 41150 KLANG, SELANGOR`

### X51005745298  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1317-TRILLIUM SG BESI` — got: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR`

### X51006008092  (address)
- **address** — expected: `NO 8, JALAN 7/118B, DESA TUN RAZAK 56000 KUALA LUMPUR, MALAYSIA` — got: `No 8, Jalan 7/118B, Desa Tun Razak 56000 Kuala Lumpur, Malaysia AEON SHAH ALAM`

### X51006008105  (total)
- **total** — expected: `65.10` — got: `70.1`

### X51006401853  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1299-SUBANG PERMAI` — got: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR`

### X51006414512  (company)
- **company** — expected: `BHPETROL PERMAS JAYA 2` — got: `null`

### X51006554841  (address)
- **address** — expected: `LOT 4674 & 4675 SELAYANG BATU 8 JALAN IPOH 68100 BATU CAVES` — got: `WISMA YAP TIEH (TAG) LOT 4674 & 4675 SELAYANG BATU 8 JALAN IPOH 68100 BATU CAVES`

### X51006619507  (address)
- **address** — expected: `NO.3, JALAN SS21/39,47400 PETALING JAYA SELANGOR` — got: `Level 6, Bangunan TH, Damansara Uptown3 No.3, Jalan SS21/39,47400 Petaling Jaya Selangor`

### X51006619564  (address)
- **address** — expected: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY 41150 KLANG, SELANGOR 1605-TMN SRI BINTANG` — got: `LOT P.T. 2811, JALAN ANGSA, TAMAN BERKELEY, 41150 KLANG, SELANGOR`

### X51008099100  (total)
- **total** — expected: `46.90` — got: `46.89`
