# GitHub Repository RAG Sistemi — Proje Yol Haritası

## Proje tanımı

GitHub repository'lerini (kaynak kod, README, dokümantasyon) girdi olarak alan;
bu içerikleri yapısal olarak chunk'lara bölen, embedding'e çevirip ChromaDB'ye kaydeden
ve kullanıcının doğal dildeki sorularına ("Bu fonksiyon ne yapıyor?",
"Authentication nasıl çalışıyor?") local LLM aracılığıyla bağlamsal cevap üreten
RAG tabanlı bir geliştirici asistanı.

---

## Literatürden alınan teknik kararlar

### Chunking stratejisi
- **Yöntem:** AST tabanlı, fonksiyon/sınıf sınırında bölme (cAST, 2025 referans alındı)
- **Gerekçe:** Sliding window yöntemi fonksiyonları ortadan böler ve semantik
  bütünlüğü bozar. GraphCoder ve CoCoMIC da yapısal chunking'in metin benzerliğini
  geçtiğini gösteriyor.
- **Kod dosyaları:** Her fonksiyon/class ayrı chunk. Çok uzun fonksiyonlarda
  ikincil aşamada sliding window fallback.
- **Doküman dosyaları:** README, .md, .rst için başlık bazlı hiyerarşik bölme.
- **Chunk metadata:** dosya yolu, satır numarası, dil, sembol adı, tip (code/doc)

### Embedding modeli
- **Model:** `nomic-embed-text` (Ollama üzerinden local, ücretsiz)
- **Gerekçe:** Kod semantiğini destekliyor, Ollama ile entegre, API key gerektirmiyor.
- **Alternatif:** `mxbai-embed-large` — daha yüksek boyut, daha iyi kalite

### Vektör veritabanı
- **Seçim:** ChromaDB
- **Gerekçe:** Hızlı prototipleme, kalıcı disk kaydı, metadata filtresi,
  Python ile kolay entegrasyon. (Strich vd. 2024 repo-QA çalışmasında da kullanılmış)

### LLM
- **Model:** Ollama local — `codellama:13b` (birincil) veya `deepseek-coder:6.7b` (hız için)
- **Gerekçe:** API key yok, tamamen local çalışır, kod anlama için özelleşmiş.

### Değerlendirme
- **Framework:** RAGAS
- **Metrikler:**
  - Answer relevance — cevap soruyla ne kadar ilgili?
  - Faithfulness — cevap retrieved context'e sadık mı?
  - Context precision — retrieved chunk'lar gerçekten işe yarıyor mu?

### Test repoları
- `https://github.com/pallets/flask` — küçük, temiz Python, iyi dokümantasyon
- `https://github.com/tiangolo/fastapi` — daha zengin, auth örnekleri mevcut

---

## Klasör yapısı

```
proje/
│
├── roadmap.md
├── requirements.txt
├── .env                        # OLLAMA_BASE_URL vb.
│
├── src/
│   ├── ingest.py               # Ana pipeline: klonla → chunk → embed → kaydet
│   ├── chunker.py              # AST tabanlı kod chunker + doküman chunker
│   ├── embedder.py             # Ollama nomic-embed-text entegrasyonu
│   ├── vectorstore.py          # ChromaDB işlemleri
│   ├── query.py                # Soru al → embed → retrieve → LLM → cevap
│   ├── llm.py                  # Ollama LLM entegrasyonu
│   └── evaluate.py             # RAGAS değerlendirme scripti
│
├── repos/                      # Klonlanan repolar
│   ├── flask/
│   └── fastapi/
│
├── vectordb/                   # ChromaDB kalıcı depolama
│
└── data/
    └── eval_questions.json     # Test soruları ve beklenen cevaplar
```

---

## Pipeline akışı

### Aşama 1 — İndeksleme (bir kez çalışır)

```
GitHub URL
    → git clone → repos/ klasörüne indir
    → Dosya tarama: .py .js .ts .md .rst .txt
    → Chunking:
        kod dosyası → AST parse → fonksiyon/class bazlı chunk
        doküman dosyası → başlık bazlı hiyerarşik chunk
    → Her chunk'a metadata ekle
    → nomic-embed-text ile embedding oluştur
    → ChromaDB'ye kaydet
```

### Aşama 2 — Sorgulama (her soruda çalışır)

```
Kullanıcı sorusu
    → nomic-embed-text ile embed et
    → ChromaDB'de top-5 benzer chunk bul
    → Chunk'ları + soruyu prompt'a ekle
    → Ollama codellama:13b'ye gönder
    → Cevabı kaynak chunk bilgisiyle birlikte döndür
```

---

## Geliştirme aşamaları

### Aşama 1 — Temel altyapı
- [ ] `requirements.txt` oluştur
- [ ] Ollama kurulumu ve model indirme
- [ ] ChromaDB bağlantısı test et
- [ ] `embedder.py` — nomic-embed-text çalışıyor mu?

### Aşama 2 — Chunking pipeline
- [ ] `chunker.py` — Python AST ile fonksiyon/class bölme
- [ ] `chunker.py` — Markdown başlık bazlı doküman bölme
- [ ] Chunk metadata yapısı tanımla
- [ ] Flask reposu üzerinde test et

### Aşama 3 — İndeksleme
- [ ] `vectorstore.py` — ChromaDB koleksiyon yönetimi
- [ ] `ingest.py` — uçtan uca klonla → chunk → embed → kaydet
- [ ] Flask ve FastAPI reposunu indeksle

### Aşama 4 — Sorgulama
- [ ] `query.py` — embed → retrieve → prompt → LLM
- [ ] `llm.py` — Ollama codellama entegrasyonu
- [ ] Prompt template tasarımı
- [ ] CLI arayüzü: `python query.py "Bu fonksiyon ne yapıyor?"`

### Aşama 5 — Değerlendirme
- [ ] `data/eval_questions.json` — 20 test sorusu hazırla
- [ ] `evaluate.py` — RAGAS ile faithfulness/relevance/precision ölç
- [ ] Flask vs FastAPI karşılaştırmalı analiz

### Aşama 6 — Rapor
- [ ] IEEE formatında rapor yaz
- [ ] cAST makale inceleme raporu
- [ ] Deneysel sonuçları tablola

---

## Referans makaleler (IEEE raporu için)

| Öncelik | Makale | Kullanım |
|---------|--------|----------|
| 1 | cAST (Zhang vd., 2025) | Bireysel inceleme makalesi |
| 2 | RepoCoder (Zhang vd., 2023, EMNLP) | Baseline sistem |
| 3 | GraphCoder (Liu vd., 2024, ASE) | Yapısal retrieval karşılaştırma |
| 4 | RAGAS (Es vd., 2024, EACL) | Değerlendirme metodolojisi |
| 5 | CoReQA (Chen vd., 2025) | Repo-QA benchmark referansı |
| 6 | On Improving Repo-Level Code QA (Strich vd., 2024) | En yakın mimari referans |

---

## requirements.txt

```
chromadb>=0.4.0
ollama>=0.1.0
gitpython>=3.1.0
tree-sitter>=0.20.0
tree-sitter-python>=0.20.0
ragas>=0.1.0
langchain>=0.1.0
langchain-community>=0.0.1
python-dotenv>=1.0.0
tqdm>=4.0.0
```

---

## Ollama kurulum komutları

```bash
sistemde olan qwen3:14b kontrol edilsin mevcutsa kullanılsın mevcut olan qwen3 modeli kullanılsın
```

---

## Notlar

- Eğitim yok, fine-tuning yok. Tüm zeka Ollama modelinden geliyor.
- Sistemin özgünlüğü: AST tabanlı chunking + hibrit kod/doküman indeksleme
- cAST makalesi chunking'i birincil araştırma değişkeni olarak ele alıyor —
  bizim sistemde bu teoriyi pratiğe taşıyoruz
