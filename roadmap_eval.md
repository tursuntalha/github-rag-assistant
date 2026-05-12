# Değerlendirme Stratejisi (roadmap.md'ye eklenecek bölüm)

---

## Sistem değerlendirme stratejisi

### Literatürden çıkan ana ders

Literatür (RAGAS, ARES, CodeRAG-Bench, RGB, RAGBench) şunu söylüyor:
RAG sistemleri tek bir "doğruluk" skoru ile ölçülmez. Retrieval ve
generation bileşenleri ayrı ayrı ölçülmeli; aksi halde kötü retrieval
iyi generation ile maskelenir ya da tam tersi olur.

---

### Değerlendirme eksenleri

Sistemimizi 3 ayrı eksende ölçeceğiz:

#### Eksen 1 — Retrieval kalitesi
"Doğru chunk'ı buluyor muyuz?"

| Metrik | Ne ölçüyor | Nasıl hesaplanır |
|--------|-----------|-----------------|
| Hit@5 | Doğru chunk top-5'te var mı? | Test sorularında manuel kontrol |
| Precision@5 | Top-5 içinde kaçı gerçekten alakalı? | Manuel etiketleme |

Nasıl test edilir: 20 test sorusu için beklenen kaynak dosyaları önceden
belirlenir. Sistem top-5 chunk döndürünce bu dosyaların içinde olup
olmadığı kontrol edilir.

#### Eksen 2 — Generation kalitesi
"Bulunan chunk'a sadık ve soruyla alakalı cevap üretiyor muyuz?"

| Metrik | Ne ölçüyor | Kaynak |
|--------|-----------|--------|
| Faithfulness | Cevap retrieved chunk'tan mı geliyor, yoksa hallucination mi? | RAGAS (Es vd., EACL 2024) |
| Answer relevance | Cevap soruyla ne kadar ilgili? | RAGAS |
| Context precision | Retrieved chunk'ların kaçı gerçekten kullanıldı? | RAGAS |

Nasıl test edilir: RAGAS kütüphanesi ile otomatik hesaplanır.
LLM-as-a-judge olarak Ollama codellama kullanılır; fakat
literatür (RAGBench, telekom çalışması) otomatik judge'ın
tek başına yetmediğini söylediğinden küçük bir manuel
doğrulama seti de tutulur.

#### Eksen 3 — Kapsam ve kullanılabilirlik
"Sistem soruyu tam karşılıyor mu, eksik ya da yanıltıcı mı?"

| Kontrol | Yöntem |
|---------|--------|
| Cevap soruyu tam karşılıyor mu? | 5 puanlık insan değerlendirmesi |
| Yanlış chunk geldiğinde sistem ne yapıyor? | Alakasız repo soruları ile stres testi |
| Kaynak gösterimi doğru mu? | Döndürülen dosya yolu manuel kontrol |

---

### Test seti tasarımı

Literatür (ARES, RAGAS) şunu öneriyor: tamamen otomatik
değerlendirme kalibre edilmeden güvenilmez. Bu yüzden
küçük ama özenle hazırlanmış bir test seti kullanıyoruz.

**20 soru, 4 kategori:**

| Kategori | Soru sayısı | Örnek |
|----------|-------------|-------|
| Mimari | 5 | "Flask uygulaması nasıl başlatılır?" |
| Fonksiyon açıklama | 5 | "before_request ne işe yarar?" |
| Dosyalar arası bağımlılık | 5 | "Auth modülü hangi dosyalarla etkileşiyor?" |
| Negatif / stres | 5 | "Flask'ta makine öğrenmesi modeli nasıl eğitilir?" |

Son kategori (negatif sorular) RGB benchmark'ından (Chen vd.,
AAAI 2024) ilham alıyor: sistem yanlış/alakasız bağlam
geldiğinde bunu reddedebilmeli.

Her soru için şunlar önceden belirlenir:
- Beklenen kaynak dosya(lar)
- Beklenen cevabın ana noktaları
- Kategori etiketi

---

### evaluate.py çalışma mantığı

```
Her test sorusu için:
    1. query.py pipeline'ını çalıştır → top-5 chunk + cevap al
    2. Hit@5 hesapla (beklenen dosya top-5'te var mı?)
    3. RAGAS ile faithfulness + answer_relevance + context_precision hesapla
    4. Sonuçları data/eval_results.json'a kaydet

Tüm sorular bittikten sonra:
    5. Ortalama metrikleri hesapla
    6. Kategori bazlı analiz yap
    7. Tablo olarak yazdır
```

---

### Değerlendirme sınırlılıkları (raporda belirtilecek)

Literatürün (telekom çalışması, RAGBench) gösterdiği üzere:
- Otomatik metrikler alan-özel içerikte kalibre gerektiriyor
- Context relevance en zor ölçülen boyut (RAGAS: 0.70 insan uyumu)
- LLM-as-a-judge için kullandığımız Ollama modeli
  GPT-4 sınıfı bir judge değil; bu bir kısıt olarak raporlanmalı
- 20 soruluk test seti istatistiksel olarak sınırlı; sonuçlar
  gösterge niteliğinde, kesin benchmark değil

---

### Referanslar (IEEE raporu için)

| Makale | Nerede kullanılıyor |
|--------|-------------------|
| RAGAS — Es vd., EACL 2024 | Faithfulness + answer relevance metodolojisi |
| ARES — Saad-Falcon vd., NAACL 2024 | LLM-judge kalibrasyon gerekçesi |
| RGB — Chen vd., AAAI 2024 | Negatif/stres test seti tasarımı |
| CodeRAG-Bench — Wang vd., NAACL 2025 | Retrieval + generation ayrı ölçme gerekçesi |
| RAGBench — Friel vd., 2024 | Otomatik judge sınırlılıkları |
