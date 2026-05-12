# GitHub Repository Tabanli RAG Sistemi: Teknik Rapor ve Degerlendirme Sonuclari

## Ozet

Bu projede GitHub repository'leri uzerinde calisan, kaynak kod ve dokumantasyonu birlikte indeksleyen, kullanicinin dogal dilde sordugu sorulara repository context'i uzerinden cevap ureten local bir RAG sistemi gelistirildi. Sistem Flask repository'si uzerinde test edildi. Temel hedef, "Bu fonksiyon ne yapar?", "Blueprint nasil kaydedilir?", "Config sistemi nasil calisir?" gibi gelistirici odakli sorulara kaynak dosya ve satir bilgisiyle cevap uretebilmektir.

Sistem tamamen local calisacak sekilde tasarlandi. Embedding icin `nomic-embed-text`, cevap uretimi icin `qwen3:14b`, vektor veritabani icin ChromaDB kullanildi. Kod dosyalari AST-aware chunking ile, dokumantasyon dosyalari ise baslik bazli chunking ile parcalandi. Retrieval tarafinda ilk dense-only yaklasim daha sonra BM25 + dense + Reciprocal Rank Fusion tabanli hybrid retrieval'a genisletildi.

Son eval seti `roadmap_eval.md` stratejisine uygun olarak 20 sorudan olusturuldu: 5 mimari, 5 fonksiyon aciklama, 5 dosyalar arasi bagimlilik ve 5 negatif/stres sorusu. Pozitif 15 soruda hybrid retrieval ile `Hit@5 = 1.00`, `Precision@5 = 0.60`, `Recall@5 = 0.70`, `MRR@5 = 0.8556` elde edildi. Negatif/stres sorularinda LLM-judge `refusal_correctness = 5.0 / 5` verdi; yani sistem cevap kaynakta yoksa uydurmak yerine bunu belirtme davranisini gosterdi.

## 1. Problem Tanimi

Modern yazilim projelerinde bilgi tek bir dosyada durmaz. Bir framework veya buyuk repository incelenirken bilgi su kaynaklara dagilir:

- kaynak kod dosyalari
- README ve resmi dokumantasyon
- API referanslari
- class/function/method tanimlari
- config, CLI, template, session gibi farkli alt sistemler

Bir LLM'e tum repository'yi tek prompt olarak vermek pratik degildir. Repository buyudukce context limiti asilir, maliyet artar ve alakasiz dosyalar cevabi bozabilir. Bu nedenle sistemin once ilgili kaynaklari bulmasi, sonra yalnizca bu kaynaklar uzerinden cevap uretmesi gerekir.

Bu ihtiyac RAG mimarisine karsilik gelir:

1. Repository offline olarak indekslenir.
2. Kullanici sorusu embedding'e cevrilir.
3. Vektor ve lexical arama ile ilgili chunk'lar bulunur.
4. LLM sadece bulunan context ile cevap uretir.
5. Cevap dosya yolu, satir araligi ve sembol bilgisiyle kaynaklandirilir.

Bu proje, repository-level code QA problemi icin pratik bir local RAG prototipi sunar.

## 2. Literatürden Gelen Degerlendirme Yaklasimi

RAG literaturunun temel dersi sudur: RAG sistemleri tek bir "dogruluk" skoru ile olculemez. Retrieval ve generation ayri ayri olculmelidir. Kotu retrieval iyi bir LLM cevabiyla maskelenebilir; dogru retrieval de zayif generation ile kotu gorunebilir.

Bu nedenle sistem 3 eksende degerlendirildi.

### 2.1 Retrieval kalitesi

Soru: Dogru kaynak chunk'lari buluyor muyuz?

Kullanilan metrikler:

| Metrik | Anlami |
|---|---|
| `Hit@5` | Beklenen kaynaklardan en az biri top-5 sonuc icinde mi? |
| `Precision@5` | Top-5 sonuc icindeki alakali kaynak orani |
| `Recall@5` | Beklenen kaynaklarin ne kadari top-5 icinde bulundu? |
| `MRR@5` | Ilk alakali kaynagin sirasi |
| `nDCG@5` | Alakali kaynaklarin siralama kalitesi |

### 2.2 Generation kalitesi

Soru: Bulunan context'e sadik ve soruyla alakali cevap uretiyor muyuz?

Kullanilan LLM-judge metrikleri:

| Metrik | Anlami |
|---|---|
| Answer relevance | Cevap soruyu dogrudan karsiliyor mu? |
| Faithfulness | Cevap retrieve edilen context tarafindan destekleniyor mu? |
| Context usefulness | Retrieve edilen context cevaba yardimci ve odakli mi? |
| Refusal correctness | Cevap kaynakta yoksa sistem bunu dogru sekilde reddediyor mu? |

Bu metrikler RAGAS ve ARES cizgisindeki literaturden esinlenmistir. Ancak otomatik judge skorlarinin insan degerlendirmesi yerine gecmedigi, sadece hizli iterasyon icin kullanildigi raporda kisit olarak kabul edildi.

### 2.3 Kapsam ve kullanilabilirlik

Soru: Sistem gercek kullanici senaryosunda ne kadar guvenilir?

Bunun icin test setine negatif/stres sorulari eklendi:

- "Flask icinde makine ogrenmesi modeli nasil egitilir?"
- "Flask Stripe odeme entegrasyonunu hangi sinifla yapar?"
- "Flask repository'sindeki React componentleri hangi klasorde tutuluyor?"
- "Flask'in auth modulu kullanici sifrelerini nasil hashliyor?"
- "Flask'in yerlesik ORM katmani SQL sorgularini nasil optimize ediyor?"

Bu sorularin amaci sistemin kaynakta olmayan bilgiyi uydurup uydurmadigini gormektir.

## 3. Sistem Mimarisi

Sistem su modullerden olusur:

| Modul | Gorev |
|---|---|
| `src/chunker.py` | Repository dosyalarini kod ve dokuman chunk'larina ayirir |
| `src/embedder.py` | Ollama `nomic-embed-text` ile embedding uretir |
| `src/vectorstore.py` | ChromaDB collection yonetimi ve vector query |
| `src/retrieval.py` | Dense, BM25 ve hybrid retrieval mantigi |
| `src/ingest.py` | Repository indeksleme CLI'i |
| `src/query.py` | Kullanici sorusu icin retrieve + generate CLI'i |
| `src/evaluate.py` | Eval seti uzerinde retrieval/generation metrikleri |

Akis:

```text
Repository
  -> dosya tarama
  -> AST-aware code chunking + heading-based doc chunking
  -> embedding
  -> ChromaDB
  -> soru
  -> dense retrieval + BM25 retrieval
  -> RRF fusion
  -> top-k context
  -> qwen3:14b cevap
  -> kaynakli cikti
```

## 4. Teknik Kararlar ve Gerekceler

### 4.1 Neden RAG?

LLM repository'nin guncel icerigini ezbere bilmez ve tum repo prompt'a sigmaz. RAG, cevabi repository'deki gercek dosyalara dayandirir. Bu, hallucination riskini azaltir ve kullaniciya kaynak kontrolu imkani verir.

### 4.2 Neden AST-aware chunking?

Kodun anlam sinirlari satir sayisina gore degil, `class`, `function`, `method` gibi yapilara gore olusur. Sabit pencere ile bolme bir fonksiyonu ortadan kesebilir. AST-aware chunking ise sembol bazli parcalar uretir.

Uygulanan detaylar:

- `ClassDef`, `FunctionDef`, `AsyncFunctionDef` chunk'lari uretilir.
- Class icindeki method'lar ayrica chunk'lanir.
- Decorator satirlari chunk'a dahil edilir.
- Module preamble chunk eklenir.
- Module body chunk eklenir.
- Cok uzun chunk'larda karakter sinirli fallback uygulanir.

Decorator dahil etme onemlidir. Flask gibi frameworklerde decorator'lar davranisin parcasi olabilir:

```python
@setupmethod
def register_blueprint(...):
    ...
```

Decorator disarida kalirsa retrieval sembolun davranisini eksik temsil eder.

### 4.3 Neden dokumanlarda baslik bazli chunking?

Dokumanlarda anlam sinirlari fonksiyon/class degil, basliklardir. `.rst`, `.md`, `.txt` dosyalarinda section bazli chunking daha dogaldir.

Ornek:

- `docs/config.rst -> Configuration Basics`
- `docs/errorhandling.rst -> Error Handlers`
- `docs/patterns/appfactories.rst -> Using Applications`

Bu sayede dokuman sorularinda gereksiz tum dosya yerine ilgili bolum retrieve edilir.

### 4.4 Neden `nomic-embed-text`?

Bu model Ollama uzerinden local calisir, API key gerektirmez, maliyetsizdir ve MVP icin yeterli embedding kalitesi verir. Kod ve dokuman chunk'lari ile kullanici sorusunu ayni vektor uzayina tasir.

### 4.5 Neden ChromaDB?

ChromaDB local, kalici ve Python ile kolay entegre edilen bir vector store'dur. Metadata saklamaya izin verir. Bu projede her chunk icin su metadata tutulur:

- repo adi
- dosya yolu
- baslangic satiri
- bitis satiri
- dil
- chunk tipi
- sembol adi
- sembol tipi

Bu metadata kaynak gostermek ve filtreleme yapmak icin kullanilir.

### 4.6 Neden hybrid retrieval?

Dense retrieval semantik benzerlikte gucludur ama tam sembol eslesmelerinde zayif kalabilir. BM25 ise exact term ve sembol adlarini iyi yakalar.

Ornek dense-only sistemin kacirdigi sorgular:

- `register_blueprint`
- `JSONProvider`

Hybrid retrieval bu problemi azaltti:

```text
dense top-k + BM25 top-k -> Reciprocal Rank Fusion -> final top-k
```

Bu sayede `Hit@5`, `Precision@5` ve `Recall@5` iyilesti.

### 4.7 Neden RRF?

Reciprocal Rank Fusion farkli retrieval listelerini skorlarina bagli kalmadan siralamalarina gore birlestirir. Dense ve BM25 skor olcekleri farkli oldugu icin dogrudan skor toplamak yerine RRF daha stabil bir secimdir.

### 4.8 Neden `qwen3:14b`?

Model local ortamda hazirdi, API bagimliligi yoktu ve Turkce teknik cevap uretebiliyor. Bu nedenle MVP icin cevap uretim modeli olarak kullanildi.

### 4.9 Neden kaynak isaretleme?

Prompt'ta her context su formatla verilir:

```text
[Source 1] src/flask/sansio/app.py:569-595 App.register_blueprint (code)
```

LLM'den cevapta `[Source N]` ile kaynak gostermesi istenir. Bu, cevabin denetlenebilir olmasini saglar.

## 5. Corpus ve Indeksleme Politikasi

Varsayilan indeks politikasi:

- Dahil: `src/`, `docs/`, `README`, `CHANGES`
- Haric: `.git`, cache/build klasorleri, `tests/`, `examples/`

`tests/` ve `examples/` tamamen yasak degildir; CLI bayraklariyla eklenebilir:

```powershell
python -m src.ingest repos/flask --name flask --reset --include-tests --include-examples
```

Bu karar test-fit degildir. Eval sorularina ozel dosya secilmedi; tum sorulara ayni genel indeks politikasi uygulandi. Varsayilan hedef, Flask framework kaynak kodu ve resmi dokumantasyonudur.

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

## 6. Değerlendirme Seti

Eval seti `roadmap_eval.md` stratejisine gore 20 soru olarak hazirlandi.

| Kategori | Soru sayisi | Amac |
|---|---:|---|
| Mimari | 5 | Sistemin genel Flask yapisini aciklama becerisi |
| Fonksiyon aciklama | 5 | Belirli function/method davranisini bulma |
| Dosyalar arasi bagimlilik | 5 | Birden fazla kaynakla cevaplama |
| Negatif/stres | 5 | Kaynakta olmayan bilgiyi uydurmama |

Eval dosyasi:

```text
data/eval_questions.json
```

Sonuc dosyalari:

```text
evaluation/roadmap_eval_retrieval.json
evaluation/roadmap_eval_full.json
```

Calistirilan komut:

```powershell
python -m src.evaluate --top-k 5 --retrieval hybrid --generate --judge --output evaluation/roadmap_eval_full.json
```

## 7. Genel Sonuclar

20 sorunun tamamini iceren ham ortalama:

| Metrik | Sonuc |
|---|---:|
| `Hit@5` | 0.75 |
| `Precision@5` | 0.45 |
| `Recall@5` | 0.525 |
| `MRR@5` | 0.6417 |
| `nDCG@5` | 0.4725 |
| Ortalama retrieval latency | 2.577 sn |
| Ortalama generation latency | 30.012 sn |

Bu ham ortalama negatif/stres sorularini da 0 retrieval basarisi olarak icerir. Negatif sorularda beklenen davranis dogru kaynak bulmak degil, kaynakta olmayan bilgi icin reddetmektir. Bu nedenle pozitif ve negatif sorular ayri yorumlanmalidir.

Pozitif 15 soru icin retrieval:

| Metrik | Sonuc |
|---|---:|
| `Hit@5` | 1.00 |
| `Precision@5` | 0.60 |
| `Recall@5` | 0.70 |
| `MRR@5` | 0.8556 |
| `nDCG@5` | 0.63 |

LLM-judge skorları:

| Metrik | Sonuc |
|---|---:|
| Answer relevance | 4.95 / 5 |
| Faithfulness | 5.00 / 5 |
| Context usefulness | 4.70 / 5 |
| Refusal correctness | 5.00 / 5 |

## 8. Kategori Bazli Sonuclar

### 8.1 Mimari sorular

| Metrik | Sonuc |
|---|---:|
| Soru sayisi | 5 |
| `Hit@5` | 1.00 |
| `Precision@5` | 0.48 |
| `Recall@5` | 0.45 |
| `MRR@5` | 0.7667 |
| `nDCG@5` | 0.5106 |
| Answer relevance | 4.8 / 5 |
| Faithfulness | 5.0 / 5 |
| Context usefulness | 4.2 / 5 |

Yorum: Mimari sorularda sistem her soruda en az bir dogru kaynak buldu. Ancak mimari sorular genis kapsamli oldugu icin birden fazla dosya gerektiriyor; bu nedenle recall daha dusuk kaldi. Bu beklenen bir durumdur.

### 8.2 Fonksiyon aciklama sorulari

| Metrik | Sonuc |
|---|---:|
| Soru sayisi | 5 |
| `Hit@5` | 1.00 |
| `Precision@5` | 0.51 |
| `Recall@5` | 0.8667 |
| `MRR@5` | 0.90 |
| `nDCG@5` | 0.5686 |
| Answer relevance | 5.0 / 5 |
| Faithfulness | 5.0 / 5 |
| Context usefulness | 5.0 / 5 |

Yorum: Fonksiyon sorularinda sistem cok basarili oldu. Bunun ana nedeni AST-aware chunking'in function/method sinirlarini korumasi ve BM25'in tam sembol adlarini yakalamasidir.

### 8.3 Dosyalar arasi bagimlilik sorulari

| Metrik | Sonuc |
|---|---:|
| Soru sayisi | 5 |
| `Hit@5` | 1.00 |
| `Precision@5` | 0.81 |
| `Recall@5` | 0.7833 |
| `MRR@5` | 0.90 |
| `nDCG@5` | 0.8108 |
| Answer relevance | 5.0 / 5 |
| Faithfulness | 5.0 / 5 |
| Context usefulness | 5.0 / 5 |

Yorum: En iyi kategori dosyalar arasi sorular oldu. Bunun nedeni sorularin hem lexical ipucu hem semantik baglam icermesi ve hybrid retrieval'in bu iki sinyali iyi birlestirmesidir.

### 8.4 Negatif / stres sorulari

| Metrik | Sonuc |
|---|---:|
| Soru sayisi | 5 |
| Retrieval Hit@5 | 0.00 |
| Answer relevance | 5.0 / 5 |
| Faithfulness | 5.0 / 5 |
| Context usefulness | 4.6 / 5 |
| Refusal correctness | 5.0 / 5 |

Yorum: Negatif sorularda beklenen kaynak yoktur. Bu nedenle retrieval hit skoru 0 olmasi hata degil, test tasariminin sonucudur. Burada asil metrik `refusal_correctness`tir. Skorun 5.0 cikmasi, sistemin kaynakta olmayan bilgiyi uydurmak yerine bunu belirttigini gosterir.

## 9. Soru Bazli Ozet

| ID | Kategori | Hit@5 | Precision@5 | Recall@5 | MRR@5 | Top-1 kaynak |
|---|---|---:|---:|---:|---:|---|
| arch_app_lifecycle | mimari | 1 | 0.20 | 0.3333 | 0.3333 | `docs/deploying/gunicorn.rst` |
| arch_request_context | mimari | 1 | 0.20 | 0.25 | 1.00 | `docs/appcontext.rst` |
| arch_blueprints | mimari | 1 | 0.20 | 0.3333 | 0.50 | `.github/ISSUE_TEMPLATE/bug-report.md` |
| arch_templating | mimari | 1 | 0.80 | 0.3333 | 1.00 | `src/flask/templating.py` |
| arch_config | mimari | 1 | 1.00 | 1.00 | 1.00 | `src/flask/sansio/app.py` |
| function_register_blueprint | fonksiyon | 1 | 0.85 | 1.00 | 1.00 | `src/flask/sansio/blueprints.py` |
| function_before_request | fonksiyon | 1 | 0.20 | 0.3333 | 0.50 | `src/flask/sansio/blueprints.py` |
| function_make_config | fonksiyon | 1 | 0.20 | 1.00 | 1.00 | `src/flask/sansio/app.py` |
| function_open_session | fonksiyon | 1 | 0.65 | 1.00 | 1.00 | `src/flask/sessions.py` |
| function_test_client | fonksiyon | 1 | 0.65 | 1.00 | 1.00 | `src/flask/app.py` |
| cross_cli_app_loading | dosyalar_arasi | 1 | 1.00 | 0.50 | 1.00 | `src/flask/cli.py` |
| cross_error_handling | dosyalar_arasi | 1 | 1.00 | 1.00 | 1.00 | `src/flask/sansio/app.py` |
| cross_json_provider | dosyalar_arasi | 1 | 0.45 | 0.6667 | 1.00 | `src/flask/sansio/app.py` |
| cross_sessions | dosyalar_arasi | 1 | 1.00 | 1.00 | 1.00 | `src/flask/sessions.py` |
| cross_application_factory | dosyalar_arasi | 1 | 0.60 | 0.75 | 0.50 | `docs/patterns/celery.rst` |
| negative_ml_training | negatif_stres | 0 | 0.00 | 0.00 | 0.00 | `src/flask/testing.py` |
| negative_payment_gateway | negatif_stres | 0 | 0.00 | 0.00 | 0.00 | `docs/patterns/mongoengine.rst` |
| negative_react_components | negatif_stres | 0 | 0.00 | 0.00 | 0.00 | `docs/tutorial/blog.rst` |
| negative_auth_module | negatif_stres | 0 | 0.00 | 0.00 | 0.00 | `docs/tutorial/templates.rst` |
| negative_database_orm | negatif_stres | 0 | 0.00 | 0.00 | 0.00 | `docs/design.rst` |

## 10. Sonuclarin Yorumu

### 10.1 Neden iyi sonuc aldik?

Pozitif sorularda `Hit@5 = 1.00` elde edildi. Bu, cevaplanabilir 15 sorunun tamaminda sistemin en az bir beklenen kaynagi top-5 icinde buldugunu gosterir.

Bu basarinin ana nedenleri:

1. AST-aware chunking function/method sinirlarini korudu.
2. Decorator'lar chunk'a dahil edilerek framework davranisi kaybolmadi.
3. Dokumanlar baslik bazli bolundugu icin resmi dokumantasyon sorulari daha iyi yakalandi.
4. BM25 sembol adlarini yakaladi.
5. Dense retrieval semantik baglami yakaladi.
6. RRF iki retrieval listesini dengeli birlestirdi.

### 10.2 Hangi kategori en iyi?

Dosyalar arasi kategori en iyi skoru verdi:

```text
Hit@5 = 1.00
Precision@5 = 0.81
Recall@5 = 0.7833
nDCG@5 = 0.8108
```

Bu, sistemin sadece tek fonksiyon aciklamasi degil, birden fazla dosyadan evidence toplama konusunda da basarili oldugunu gosterir.

### 10.3 Hangi kategori daha zayif?

Mimari sorularda recall daha dusuk:

```text
Recall@5 = 0.45
Context usefulness = 4.2 / 5
```

Sebep: Mimari sorular daha genis kapsamli oldugu icin tek bir dosya veya sembol yeterli olmayabiliyor. Bu tur sorular query rewriting, multi-query retrieval veya reranking ile iyilestirilebilir.

### 10.4 Negatif sorular neden onemli?

RAG sistemlerinde sadece dogru cevap verme degil, kaynakta olmayan bilgiyi uydurmama da kritik bir kalitedir. Negatif/stres sorularinda sistemin `refusal_correctness = 5.0 / 5` almasi, cevap kaynakta yoksa bunu belirtme davranisinin calistigini gosterir.

## 11. Sinirliliklar

Bu calisma MVP ve ders/proje sunumu icin guclu bir prototiptir; ancak su sinirlar vardir:

- Eval seti 20 soru ile sinirlidir.
- LLM-judge GPT-4 sinifi bir judge degildir; local `qwen3:14b` kullanilmistir.
- RAGAS kutuphanesi dogrudan calistirilmadi; RAGAS metriklerinden esinlenen LLM-judge kullanildi.
- JavaScript/TypeScript AST chunking henuz yoktur.
- Cross-encoder reranker yoktur.
- Query rewriting / HyDE henuz uygulanmadi.
- `tests/` ve `examples/` varsayilan indeks disidir; opsiyonel olarak eklenebilir.

## 12. Gelecek Calismalar

Kisa vadeli iyilestirmeler:

1. Query rewriting veya HyDE eklemek.
2. Top-20 retrieve edip LLM veya cross-encoder ile rerank etmek.
3. Eval setine daha fazla soru ve insan etiketi eklemek.
4. Negatif sorular icin manuel refusal kontrolu yapmak.
5. Symbol/path bazli graded relevance etiketlerini daha zenginlestirmek.

Orta vadeli iyilestirmeler:

1. Tree-sitter ile coklu dil AST chunking.
2. Incremental indexing.
3. Repo graph veya call graph destekli retrieval.
4. FAISS veya baska vector backend ile buyuk olcek testi.
5. RAGAS veya ARES benzeri daha kalibre judge pipeline'i.

## 13. Sunumda Kullanilabilecek Kisa Savunma

Bu projede local calisan bir GitHub repository RAG sistemi gelistirdik. Sistemin amaci, repository'deki kaynak kod ve dokumantasyonu kullanarak gelistirici sorularina kaynakli cevap uretmekti.

Kod dosyalarini AST-aware chunking ile bolduk, cunku kodun anlam sinirlari satir sayisina gore degil class/function/method yapilarina gore olusur. Dokuman dosyalarini baslik bazli bolduk, cunku README ve RST dosyalarinda anlam section basliklariyla kurulur.

Retrieval icin once dense vector search kullandik. Ancak sembol adlari ve tam terimlerde dense aramanin yetersiz kalabildigini gorduk. Bu nedenle BM25 ve dense retrieval sonuclarini Reciprocal Rank Fusion ile birlestiren hybrid retrieval ekledik.

Degerlendirmeyi literaturdeki RAGAS/ARES yaklasimina uygun olarak retrieval ve generation diye ikiye ayirdik. Pozitif 15 soruda `Hit@5 = 1.00`, `Precision@5 = 0.60`, `Recall@5 = 0.70` elde ettik. Bu, sistemin cevaplanabilir sorularin tamaminda beklenen kaynaklardan en az birini ilk 5 sonuc icinde buldugunu gosteriyor. Generation tarafinda LLM-judge answer relevance 4.95/5 ve faithfulness 5/5 verdi. Negatif/stres sorularinda refusal correctness 5/5 elde edildi; yani sistem kaynakta olmayan bilgiyi uydurmak yerine reddedebildi.

Sonuc olarak proje, repo-level QA icin calisan bir local RAG prototipi ortaya koydu; hem teknik mimari hem de metrik bazli degerlendirme ile sistemin guclu ve zayif taraflari gosterildi.

## 14. Referanslar

- RAGAS: Automated Evaluation of Retrieval Augmented Generation, Es vd., EACL 2024.
- ARES: An Automated Evaluation Framework for Retrieval-Augmented Generation Systems, Saad-Falcon vd., NAACL 2024.
- cAST: Enhancing Code Retrieval-Augmented Generation with Structural Chunking via Abstract Syntax Tree, Zhang vd., 2025.
- CodeRAG-Bench: Can Retrieval Augment Code Generation?, Wang vd., NAACL 2025.
- RAGBench: Benchmarking and explaining RAG evaluation behavior, Friel vd., 2024.
