"""Pipeline A: image -> preprocessing -> OCR -> LLM -> Receipt. Owners: (2) OCR, (4) LLM extraction

(2) OCR kısmı: EasyOCR + OpenCV ön işleme (gri ton, büyütme, CLAHE kontrast,
gürültü azaltma, eğiklik düzeltme) + satır sıralama + OCR hata temizliği.

Tek başına deneme:
    python -m app.ocr_pipeline.pipeline data/samples/X51005676546.jpg
"""
import re
import sys
from typing import Callable, Optional

import cv2
import numpy as np

from app.extraction.schema import Receipt

# Model bir kere yüklensin (ilk çalıştırmada indirir, biraz sürer)
_reader = None


def get_reader():
    global _reader
    if _reader is None:
        import easyocr  # ağır kütüphane, sadece ilk kullanımda yüklenir

        _reader = easyocr.Reader(["en", "tr"], gpu=False)
    return _reader


def on_isle(image_bytes: bytes):
    """Görüntüyü OCR için hazırlar: gri ton, büyütme, kontrast, gürültü azaltma, eğiklik düzeltme."""
    img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Görsel okunamadı (desteklenmeyen format olabilir, örn. HEIC)")

    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Küçük fotoğrafları büyüt (OCR küçük yazıda zorlanır)
    h, w = gri.shape
    if w < 1000:
        oran = 1000 / w
        gri = cv2.resize(gri, None, fx=oran, fy=oran, interpolation=cv2.INTER_CUBIC)

    # Kontrast artırma (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gri = clahe.apply(gri)

    # Gürültü azaltma (hafif)
    gri = cv2.fastNlMeansDenoising(gri, h=5)

    # Hafif eğikliği düzelt
    gri = egiklik_duzelt(gri)
    return gri


def egiklik_duzelt(gri):
    """Yazıların açısını bulup görüntüyü düzeltir (sadece küçük eğiklikler, ±15 derece)."""
    ters = cv2.bitwise_not(gri)
    _, esik = cv2.threshold(ters, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    noktalar = np.column_stack(np.where(esik > 0))[:, ::-1].astype(np.float32)  # (x, y)
    if len(noktalar) < 50:
        return gri
    aci = cv2.minAreaRect(noktalar)[-1]
    # Açıyı -45..45 aralığına getir
    while aci > 45:
        aci -= 90
    while aci < -45:
        aci += 90
    if abs(aci) < 0.5 or abs(aci) > 15:  # zaten düz ya da emin değiliz -> dokunma
        return gri
    h, w = gri.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), aci, 1.0)
    return cv2.warpAffine(gri, M, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def ocr_text(image_bytes: bytes) -> str:
    """(2) Fiş görselini (bytes) alır, okunan metni satır satır döndürür."""
    img = on_isle(image_bytes)
    sonuclar = get_reader().readtext(img, detail=1, paragraph=False)
    return temizle(satirlara_diz(sonuclar))


def temizle(metin):
    """OCR'ın sık yaptığı küçük hataları düzeltir."""
    satirlar = []
    for satir in metin.split("\n"):
        # 1) Sayı içindeki boşluklar: "15 .00" / "400 . 00" -> "15.00" / "400.00"
        satir = re.sub(r"(\d)\s*([.,])\s*(\d)", r"\1\2\3", satir)
        # 2) Rakam gibi görünen kelimelerde o/O -> 0: "0oo" -> "000"
        satir = re.sub(r"\b(?=[0-9oO]*\d)[0-9oO]+\b",
                       lambda m: m.group().replace("o", "0").replace("O", "0"), satir)
        # 3) Birimden önce 1 yerine I/l okunmuş: "IL" -> "1L", "IKG" -> "1KG"
        satir = re.sub(r"\b[Il](?=(L|LT|KG|G|ML)\b)", "1", satir)
        # 4) Fazla boşlukları teke indir
        satir = re.sub(r"\s+", " ", satir).strip()
        satirlar.append(satir)
    return "\n".join(satirlar)


def satirlara_diz(sonuclar):
    """EasyOCR parçalarını yukarıdan aşağı, soldan sağa sıralayıp satırlara birleştirir."""
    parcalar = []
    for kutu, yazi, _ in sonuclar:
        ys = [p[1] for p in kutu]
        xs = [p[0] for p in kutu]
        parcalar.append(((min(ys) + max(ys)) / 2, min(xs), max(ys) - min(ys), yazi))
    parcalar.sort()
    satirlar, mevcut, son_y = [], [], None
    for y, x, yuk, yazi in parcalar:
        if son_y is not None and abs(y - son_y) > yuk * 0.6:
            satirlar.append(mevcut)
            mevcut = []
        mevcut.append((x, yazi))
        son_y = y
    if mevcut:
        satirlar.append(mevcut)
    return "\n".join("  ".join(t for _, t in sorted(s)) for s in satirlar)


def run_ocr_pipeline(
    image_bytes: bytes,
    llm: Optional[Callable[[str], str]] = None,
    question: Optional[str] = None,
) -> Receipt:
    text = ocr_text(image_bytes)  # (2) bitti
    if llm is None:
        # TODO (4): LLM çağıran fonksiyonu (prompt -> cevap metni) buraya bağla
        return Receipt()
    from app.extraction.retry import extract_from_ocr_text
    result = extract_from_ocr_text(text, llm, question=question)
    return result.receipt or Receipt()


def run_ocr_pipeline_detailed(
    image_bytes: bytes,
    llm: Optional[Callable[[str], str]] = None,
    question: Optional[str] = None,
) -> dict:
    """Arayüz (7) için: fiş bilgileri + OCR metni + LLM deneme sayısı.

    question: kullanıcının fişe dair sorusu (örn. "Toplam ne kadar?"), LLM'e iletilir.

    Dönen sözlük:
        receipt  -> fiş alanları (Receipt.model_dump)
        ocr_text -> OCR'ın okuduğu düz metin
        attempts -> LLM'in kaç denemede geçerli JSON verdiği (LLM bağlı değilse 0)
        error    -> son deneme hatası varsa mesajı, yoksa None
    """
    text = ocr_text(image_bytes)
    if llm is None:
        # TODO (4): LLM bağlanınca attempts gerçek değeri gösterecek
        return {"receipt": Receipt().model_dump(mode="json"), "ocr_text": text,
                "attempts": 0, "error": None}
    from app.extraction.retry import extract_from_ocr_text
    result = extract_from_ocr_text(text, llm, question=question)
    return {
        "receipt": (result.receipt or Receipt()).model_dump(mode="json"),
        "ocr_text": text,
        "attempts": result.attempts,
        "error": result.error,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python -m app.ocr_pipeline.pipeline fis.jpg")
        sys.exit(1)
    with open(sys.argv[1], "rb") as f:
        print(ocr_text(f.read()))
