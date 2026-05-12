# GitHub Repository RAG Sistemi - Teknik Yontemler ve Degerlendirme Raporu

Bu rapor, Flask repository'si uzerinde calisan CLI MVP'nin teknik kararlarini, literaturde kullanilan metrikleri ve bizim sistemin olcum sonuclarini sunumda savunulabilecek sekilde ozetler.

## 1. Proje Hedefi

Hedef, bir GitHub repository'sindeki kaynak kod ve dokumantasyonu indeksleyen, kullanici sorusuna ilgili repo parcalarini retrieve ederek local LLM ile kaynakli cevap ureten bir RAG sistemidir.

Pipeline:

1. Repository anlamli chunk'lara bolunur.
2. Chunk'lar `nomic-embed-text` ile embedding'e cevrilir.
3. Embedding'ler ChromaDB'ye kaydedilir.
4. Soru dense embedding ve lexical BM25 ile aranir.
5. Dense + BM25 sonuclari RRF ile birlestirilir.
6. Top-k context `qwen3:14b` modeline verilir.
7. Cevap `[Source N]` kaynak isaretleriyle uretilir.

## 2. Kullanilan Teknikler ve Nedenleri

### 2.1 RAG mimarisi

LLM'e tum repository'yi vermek hem context limiti hem maliyet hem de guncellik acisindan pratik degildir. RAG, soruyla ilgili kaynak parcalarini secip LLM'e verir.

Bu sayede:

- Cevaplar gercek repo dosyalarina dayanir.
- Gereksiz dosyalar prompt'a girmez.
- Kaynak dosya, satir araligi ve sembol adi kullaniciya gosterilebilir.

### 2.2 AST-aware kod chunking

Kod dosyalarinda sabit satir araliklari kullanmak fonksiyonlari veya class'lari ortadan bolebilir. Bu nedenle Python dosyalari AST ile okunur ve class/function/method seviyesinde chunk'lanir.

Ek iyilestirmeler:

- Decorator satirlari chunk'a dahil edildi. Bu Flask/FastAPI tarzı frameworklerde kritik, cunku `@setupmethod`, `@app.route`, `@property` gibi anlam decorator'da olabilir.
- Module preamble chunk eklendi. Import'lar, module docstring ve module-level sabitler artik tamamen kaybolmuyor.
- Module body chunk eklendi. Class/function disindaki top-level ifadeler de indekslenebiliyor.

Bu yaklasim tam cAST algoritmasi degildir; cAST'tan esinlenen AST-aware function/class chunking'dir. Tam cAST recursive AST split + sibling merge yapar. Bizim MVP'de hedef, dusuk eforla semantik sinirlari korumaktir.

### 2.3 Dokumanlarda baslik bazli chunking

README, `.rst` ve `.md` dosyalarinda anlam sinirlari class/function degil, section basliklaridir. Bu nedenle dokuman dosyalari baslik bazli bolunur.

Ornek: `docs/config.rst` icinde `Configuration Basics`, `Configuring from Environment Variables` gibi bolumler ayri chunk olabilir.

### 2.4 Corpus politikasi

MVP'de varsayilan corpus kaynak kod + resmi dokumantasyon olarak sinirlandirildi:

- Dahil: `src/`, `docs/`, `README`, `CHANGES`
- Varsayilan haric: `tests/`, `examples/`, build/cache/.git

Bu bir test-fit degildir; tum sorulara ayni genel indeksleme politikasi uygulanir. Yine de `tests/` ve `examples/` bazen zengin kullanim ornekleri icerir. Bu nedenle artik ingest komutunda opsiyonel bayraklar var:

```powershell
python -m src.ingest repos/flask --name flask --reset --include-tests --include-examples
```

Sunumda dogru ifade:

> MVP'de ana bilgi kaynagi framework kaynak kodu ve resmi dokumantasyon olarak sinirlandirildi. Test ve ornek dosyalari istege bagli olarak indekse alinabilir.

### 2.5 Dense + BM25 hybrid retrieval

Ilk sistem sadece dense embedding aramasi yapiyordu. Bu, dogal dil sorularinda iyi calissa da sembol adlari ve tam terimler icin zayif kalabiliyor.

Ornek:

- `register_blueprint`
- `JSONProvider`
- `SecureCookieSessionInterface`

Bu nedenle hybrid retrieval eklendi:

1. Dense retrieval: ChromaDB cosine similarity.
2. Sparse retrieval: lokal BM25.
3. Fusion: Reciprocal Rank Fusion (RRF).

Neden iyi?

- Dense retrieval semantik benzerligi yakalar.
- BM25 tam kelime/sembol eslesmelerini yakalar.
- RRF iki listenin guclu taraflarini birlestirir.

### 2.6 Metadata filtreleri

`query.py` artik repo ve chunk tipi filtresi destekler:

```powershell
python -m src.query "config nasil calisir?" --repo flask --chunk-type doc
```

Bu ozellikle birden fazla repo indekslendiginde onemlidir. Aksi halde Flask sorusuna FastAPI chunk'i gelebilir.

### 2.7 Embed model tutarliligi

Chroma collection metadata'sina embedding modeli yazildi:

```text
embed_model = nomic-embed-text
```

Eger kullanici ayni collection'i farkli embedding modeliyle acarsa sistem hata verir ve `--reset` onerir. Bu, sessizce bozuk retrieval uretilmesini engeller.

### 2.8 Prompt kaynak isaretleme

Prompt artik her context parcasini acik kaynak basligi ile verir:

```text
[Source 1] src/flask/sansio/app.py:569-595 App.register_blueprint (code)
```

LLM'den cevapta `[Source N]` kullanmasi istenir. Bu, kullanicinin cevabi dogrulamasini kolaylastirir ve faithfulness degerlendirmesine yardim eder.

## 3. Literaturde Kullanilan RAG Metrikleri

RAG iki ayri parcadan olusur: retrieval ve generation. Bu nedenle tek skor yeterli degildir.

### 3.1 Retrieval metrikleri

| Metrik | Ne olcer? |
|---|---|
| `Hit@k` | Ilk k sonuc icinde en az bir dogru kaynak var mi? |
| `Precision@k` | Ilk k sonucun ne kadari alakali? |
| `Recall@k` | Beklenen kaynaklarin ne kadari bulundu? |
| `MRR@k` | Ilk alakali kaynak kacinci sirada? |
| `nDCG@k` | Alakali kaynaklar siralama olarak ne kadar iyi? |

Code-RAG literaturunde cAST gibi calismalar `nDCG`, `Precision`, `Recall`; generation icin de `Pass@k` gibi metrikler kullanir.

### 3.2 Answer metrikleri

RAGAS ve ARES cizgisinde one cikan metrikler:

| Metrik | Ne olcer? |
|---|---|
| Answer relevance | Cevap soruya dogrudan cevap veriyor mu? |
| Faithfulness | Cevaptaki iddialar retrieve edilen context tarafindan destekleniyor mu? |
| Context usefulness | Retrieve edilen context soru icin yararli mi? |

Biz bu skorlar icin LLM-judge kullandik. Bu skorlar hizli iterasyon icin yararlidir, fakat insan degerlendirmesinin yerine gecmez.

## 4. Eval Kurulumu

Eval seti: `data/eval_questions.json`

Kapsam:

- 10 Flask sorusu
- Her soru icin beklenen kaynak path'leri
- Her soru icin kisa referans cevap

Calistirilan komutlar:

```powershell
python -m src.ingest repos/flask --name flask --reset
python -m src.evaluate --top-k 5 --retrieval dense --output evaluation/retrieval_dense_results.json
python -m src.evaluate --top-k 5 --retrieval hybrid --output evaluation/retrieval_hybrid_results.json
python -m src.evaluate --top-k 5 --retrieval hybrid --generate --judge --output evaluation/full_hybrid_results.json
```

Indeks son durumu:

| Deger | Sonuc |
|---|---:|
| Toplam chunk | 1037 |
| Kod chunk | 527 |
| Dokuman chunk | 510 |
| Module preamble chunk | 21 |
| Module body chunk | 13 |
| Embedding modeli | `nomic-embed-text` |
| LLM | `qwen3:14b` |
| Vector DB | ChromaDB |

## 5. Sonuclar

### 5.1 Dense vs hybrid retrieval

`top-k = 5` icin:

| Metrik | Dense | Hybrid BM25+Dense+RRF |
|---|---:|---:|
| `Hit@5` | 0.80 | **0.90** |
| `Precision@5` | 0.48 | **0.54** |
| `Recall@5` | 0.4833 | **0.6167** |
| `MRR@5` | **0.80** | 0.625 |
| `nDCG@5` | **0.5386** | 0.5256 |
| Ortalama retrieval latency | 2.167 sn | 2.467 sn |

Yorum:

- Hybrid retrieval daha fazla dogru kaynagi yakaladi: `Hit@5`, `Precision@5`, `Recall@5` artti.
- MRR ve nDCG biraz dustu; cunku BM25 bazen lexical olarak guclu ama sunum/eval etiketi acisindan ikinci derecede kalan kaynaklari top-1'e tasiyabiliyor.
- Genel QA amaci icin `Hit@5` ve `Recall@5` artisi degerli, cunku LLM'e cevap icin daha fazla gerekli evidence gidiyor.

### 5.2 Hybrid answer / judge sonuclari

| Metrik | Sonuc |
|---|---:|
| Answer relevance | 5.0 / 5 |
| Faithfulness | 5.0 / 5 |
| Context usefulness | 5.0 / 5 |
| Ortalama generation latency | 39.674 sn |

Not: LLM-judge skorlarinin hepsi 5 cikti. Bu, cevaplarin kaynakli ve ilgili oldugunu gosterir; ancak otomatik judge'lar fazla iyimser olabilir. Bu nedenle ana bilimsel kanit retrieval metrikleri ve hata analizidir.

### 5.3 Hybrid soru bazli retrieval tablosu

| Soru ID | Hit@5 | Precision@5 | Recall@5 | MRR@5 | nDCG@5 | Top-1 kaynak |
|---|---:|---:|---:|---:|---:|---|
| config_basics | 1 | 0.80 | 1.00 | 0.50 | 0.6608 | `src/flask/sansio/app.py` |
| blueprint_registration | 1 | 0.20 | 0.3333 | 0.25 | 0.1461 | `CHANGES.rst` |
| request_context | 0 | 0.00 | 0.00 | 0.00 | 0.0000 | `docs/appcontext.rst` |
| sessions | 1 | 0.60 | 1.00 | 1.00 | 0.6992 | `src/flask/sessions.py` |
| json_provider | 1 | 0.20 | 0.50 | 0.50 | 0.2140 | `src/flask/sansio/app.py` |
| cli_loading | 1 | 1.00 | 0.50 | 1.00 | 1.0000 | `src/flask/cli.py` |
| templating | 1 | 0.80 | 0.3333 | 1.00 | 0.8304 | `src/flask/templating.py` |
| error_handling | 1 | 1.00 | 1.00 | 1.00 | 1.0000 | `src/flask/sansio/app.py` |
| testing_client | 1 | 0.40 | 1.00 | 0.50 | 0.3601 | `src/flask/app.py` |
| application_factory | 1 | 0.40 | 0.50 | 0.50 | 0.3452 | `docs/patterns/celery.rst` |

## 6. Hata Analizi

### 6.1 Hybrid retrieval neyi iyilestirdi?

Dense-only sistemde iki soru tamamen kaciyordu:

- `blueprint_registration`
- `json_provider`

Hybrid retrieval bu iki soruda beklenen kaynaklari top-5 icine alabildi. Bu, sembol adlari ve teknik terimler icin BM25'in gerekli oldugunu gosterir.

Ornek query:

```powershell
python -m src.query "Blueprint register_blueprint nasil calisir?" --top-k 3 --retrieval hybrid --show-context
```

Top kaynaklar:

1. `src/flask/sansio/blueprints.py:255-271 Blueprint.register_blueprint`
2. `src/flask/sansio/app.py:569-595 App.register_blueprint`
3. `src/flask/sansio/blueprints.py:251-320 Blueprint#part3`

Bu, dense + lexical fusion'in gercek sembol aramalarinda pratik faydasini gosterir.

### 6.2 Neden MRR dustu?

Hybrid sistem bazi sorularda alakali ama eval setinde beklenen path olarak yazilmamis kaynaklari yukari tasidi. Ornegin `request_context` sorusunda `docs/appcontext.rst` top-1 geldi. Bu dosya Flask context mantigi icin gercekten alakali, fakat eval setindeki expected path listesinde yoktu.

Bu, path bazli binary relevance'in siniridir. Bu nedenle eval scriptine graded relevance destegi eklendi:

- path + symbol eslesirse yuksek skor
- path eslesirse alakali
- symbol eslesirse kismi alakali
- aksi halde 0

Mevcut eval setinde henuz her soru icin symbol etiketi yok; bu gelistirilebilir.

### 6.3 Nerede zayif kaldik?

Hala acik noktalar:

- `request_context` gibi kavramsal sorularda expected path listesi fazla dar kalabiliyor.
- BM25 + RRF siralamasi her zaman en iyi top-1'i vermiyor.
- Cross-encoder veya LLM reranker henuz yok.
- Query rewriting / HyDE henuz uygulanmadi.
- JavaScript/TypeScript icin AST chunking yok.

## 7. Sunumda Kullanilabilecek Teknik Savunma

**Neden RAG?** Repository'nin tamamini prompt'a koyamayiz. RAG, ilgili kaynaklari bulur ve cevabi bu kaynaklara dayandirir.

**Neden AST-aware chunking?** Kodun anlam sinirlari satir sayisi degil function/class/method yapilaridir. Decorator ve module-level kodlar da eklendiginden framework davranislari daha iyi korunur.

**Neden dokumanlarda baslik chunking?** Dokumanlarda anlam birimleri section basliklaridir; bu nedenle README/RST/MD dosyalari baslik bazli bolundu.

**Neden hybrid retrieval?** Dense retrieval semantik olarak iyi, BM25 ise sembol ve tam terim eslesmelerinde iyi. RRF ile ikisinin sonucu birlestirildi. Bu, `Hit@5` skorunu 0.80'den 0.90'a, `Recall@5` skorunu 0.4833'ten 0.6167'ye cikardi.

**Neden ChromaDB?** MVP icin lokal, kalici, metadata destekli ve Python ile kolay entegre edilen vector store saglar.

**Neden `nomic-embed-text`?** Local calisir, API key gerektirmez ve Ollama ile kolay embedding uretir.

**Neden `qwen3:14b`?** Local ortamda hazirdir, kod/dokuman context'inden Turkce aciklama uretebilir.

**Sonuc ne?** Flask repository'si 1037 chunk'a ayrildi. Hybrid retrieval ile 10 soruluk eval setinde `Hit@5 = 0.90`, `Precision@5 = 0.54`, `Recall@5 = 0.6167` elde edildi. Bu, sistemin cogunlukla gerekli kaynaklari ilk 5 context icinde buldugunu gosterir.

## 8. Kaynaklar

- RAGAS: Automated Evaluation of Retrieval Augmented Generation, arXiv: https://arxiv.org/abs/2309.15217
- RAGAS HTML metni: https://ar5iv.labs.arxiv.org/html/2309.15217v2
- ARES: An Automated Evaluation Framework for Retrieval-Augmented Generation Systems, arXiv: https://arxiv.org/abs/2311.09476
- ARES HTML metni: https://ar5iv.labs.arxiv.org/html/2311.09476v2
- cAST: Enhancing Code Retrieval-Augmented Generation with Structural Chunking via Abstract Syntax Tree, arXiv: https://arxiv.org/abs/2506.15655
- cAST ACL Anthology PDF: https://aclanthology.org/anthology-files/anthology-files/pdf/findings/2025.findings-emnlp.430.pdf
