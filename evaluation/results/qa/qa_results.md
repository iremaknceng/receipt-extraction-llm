# Question answering (24 questions, 14 Turkish test receipts)

| Metric | OCR+LLM | VLM |
|---|---|---|
| Answerable questions correct | 17 / 20 | 20 / 20 |
| Unanswerable questions correctly left empty | 3 / 4 | 4 / 4 |
|   of which number | 10 / 13 | 13 / 13 |
|   of which text | 7 / 7 | 7 / 7 |
|   of which none | 3 / 4 | 4 / 4 |
| Failed runs (API error) | 0 | 0 |

# Wrong answers


## OCR+LLM

- **Q03** (TR003) Bu fişte toplam KDV ne kadar? — expected: `45.45` — got: `None`
- **Q06** (TR007) Satılan ürünün KDV oranı yüzde kaç? — expected: `20` — got: `None`
- **Q10** (TR014) Sütaş yoğurdun fiyatı ne kadar? — expected: `149.95` — got: `97,50 TL`
- **Q22** (TR014) Ne kadar bahşiş bırakılmış? — expected: `None` — got: `Fişte bahşiş bilgisi bulunmamaktadır.`

## VLM

