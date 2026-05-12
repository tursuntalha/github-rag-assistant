# RAG Sistemi — İyileştirme Notları

Bu dosya, mevcut RAG pipeline'ının genel mantığıyla ilgili tespit edilen
sorunları ve önerilen düzenlemeleri toplar. Model seçimi (qwen3:14b) tartışma
dışıdır; aşağıdaki maddeler chunking, retrieval, indeksleme ve değerlendirme
mantığına odaklanır.

## Uygulama durumu

Bu notlardan ilk turda uygulananlar:

- Decorator satırları chunk'a dahil edildi.
- Module preamble ve module body chunk'ları eklendi.
- `tests/` ve `examples/` için `--include-tests` / `--include-examples`
  bayrakları eklendi.
- Dense + BM25 + RRF hybrid retrieval eklendi.
- `--repo` ve `--chunk-type` metadata filtreleri eklendi.
- Chroma collection metadata'sına `embed_model` kontrolü eklendi.
- Prompt kaynak başlıkları `[Source N] path:line symbol` formatına taşındı.
- Eval tarafına hybrid retrieval ve graded relevance altyapısı eklendi.

---

## 1. Chunker — Decorator'lar chunk'ın dışında kalıyor

**Sorun:**
`src/chunker.py` içindeki `_chunk_ast_node` fonksiyonu `node.lineno` değerini
kullanıyor. Python AST'sinde `lineno`, `def` veya `class` anahtar kelimesinin
satırından başlar ve **decorator satırlarını atlar**.

Flask, FastAPI gibi framework'lerde kodun anlamlı kısmı sıklıkla decorator'da
bulunur (`@app.route("/login")`, `@pytest.fixture`, `@property`). Bu bilgi
kaybolduğunda retrieval ciddi şekilde zayıflar.

**Çözüm:**
`node.decorator_list` boş değilse en küçük `decorator.lineno`'yu başlangıç
satırı olarak kullan:

```python
start_line = getattr(node, "lineno", 1)
if getattr(node, "decorator_list", None):
    start_line = min(dec.lineno for dec in node.decorator_list)
```

---

## 2. Chunker — Modül seviyesi kod indekslenmiyor

**Sorun:**
`chunk_python_file` yalnızca `ClassDef`, `FunctionDef` ve `AsyncFunctionDef`
düğümlerini topluyor. Bunun dışındaki her şey (`import`'lar, modül seviyesi
sabitler, `app = Flask(__name__)` türü atamalar, `if __name__ == "__main__"`
blokları) hiçbir chunk'a girmiyor.

Bu, "Flask uygulaması nasıl başlatılıyor?" gibi sorular için kritik bilgi
kaybı demek.

**Çözüm:**
İlk class/function düğümünden önceki satırları "module preamble" olarak ayrı
bir chunk yap. Ayrıca top-level Assign / If / Expr düğümlerini de toplayıp
yakın olanları tek bir "module body" chunk'ında birleştir.

---

## 3. Chunker — `tests` klasörü varsayılan olarak ignore ediliyor

**Sorun:**
`DEFAULT_IGNORE_DIRS` içinde `"tests"` var. Ama Flask gibi olgun
projelerde örnek kullanım kodunun en zengin olduğu yer testlerdir.
"Blueprint nasıl register edilir?" sorusunun en net cevabı çoğunlukla
`tests/test_blueprints.py` içindedir.

**Çözüm:**
İki seçenek:
- `"tests"`'i ignore listesinden çıkar.
- CLI'ye `--include-tests / --no-tests` bayrağı ekle ve varsayılanı dahil
  etmek olarak ayarla.

---

## 4. Chunker — Sadece Python destekleniyor

**Sorun:**
`CODE_EXTENSIONS = {".py"}`. Yol haritasında `.js`, `.ts` de listelenmiş ama
desteklenmiyor. Test reposu Flask olduğu için bugün sorun değil, ama:

- JavaScript / TypeScript dosyaları olan repolar tamamen kayboluyor.
- Python dışı dosyalar şu an Python parser'a hiç gitmiyor; desteklenen
  extension listesinde olmadıkları için indeks dışı kalıyor. `SyntaxError`
  fallback'i yalnızca `.py` dosyaları için geçerli.

**Çözüm:**
Kısa vadede: yol haritasını "yalnızca Python" olarak güncelle veya `.js/.ts`
dosyalarını da en azından doküman fallback'iyle indeksle.
Uzun vadede: `tree-sitter` ile çoklu dil AST desteği.

---

## 5. Retrieval — Sadece dense arama var, hibrit yok

**Sorun:**
Yol haritası "hibrit kod/doküman indeksleme" diyor, ancak `query.py`
yalnızca dense (embedding tabanlı cosine) arama yapıyor. Kod sorgularında
sembol adı veya hata mesajı gibi **tam eşleşme** gerektiren durumlarda dense
arama yetersiz kalır.

Örnek: kullanıcı `register_blueprint` arıyorsa, isim geçen chunk'ı
yakalamak için sparse retrieval (BM25) çok daha güvenilirdir.

**Çözüm:**
- `rank_bm25` (saf Python, bağımlılık yok denecek kadar hafif) ile
  paralel BM25 indeksi tut.
- Top-K BM25 + Top-K dense sonuçlarını **Reciprocal Rank Fusion (RRF)** ile
  birleştir.
- IEEE rapor için "dense vs hybrid" karşılaştırması güçlü bir katkı olur.

---

## 6. Retrieval — Reranking yok

**Sorun:**
Top-5 chunk LLM'e olduğu gibi gidiyor. Ancak retrieval distance'ı semantik
yakınlığı kabaca ölçüyor; özellikle uzun chunk'larda sorgu-chunk uyumu
yüzeysel kalabiliyor.

**Çözüm:**
İki hafif seçenek:
- Cross-encoder reranker (ör. `BAAI/bge-reranker-base` — ama yerel Ollama
  ekosisteminde değil; opsiyonel bırakılabilir).
- LLM tabanlı "is this chunk relevant?" tek-token reranker — ekstra
  bağımlılık yok, mevcut Ollama LLM ile yapılabilir.

---

## 7. Retrieval — Metadata filtresi kullanılmıyor

**Sorun:**
`vectorstore.query` sadece embedding ile sorgu atıyor; metadata filtresi
yok. Hâlbuki ChromaDB `where` parametresini destekliyor.

Kullanıcı "Flask'ta config nasıl çalışıyor?" diye sorduğunda sistem
"FastAPI"den dönen chunk'ları da getirebilir (eğer ikinci repo da
indekslenmişse).

**Çözüm:**
- `query.py`'ye `--repo` ve `--chunk-type {code,doc,all}` bayrakları ekle.
- Soru içinde repo adı geçiyorsa otomatik filtre uygula (regex ile basit
  tespit yeter).

---

## 8. İndeksleme — Embed modeli ile collection arasında tutarlılık denetimi yok

**Sorun:**
Kullanıcı `OLLAMA_EMBED_MODEL`'i değiştirip aynı collection'a yeni chunk'lar
yazarsa, vektör boyutu uyumsuzluğu veya semantik karışım oluşur. Daha
kötüsü: sorgu vektörü farklı modelden geliyorsa retrieval sessizce çok
kötü çalışır ama hata vermez.

**Çözüm:**
Collection oluşturulurken metadata'ya `embed_model` adını yaz; her açılışta
mevcut `settings.embed_model` ile karşılaştır. Uyumsuzsa hata fırlat veya
uyarı ver ve `--reset` öner.

```python
self.client.get_or_create_collection(
    name=self.collection_name,
    metadata={"hnsw:space": "cosine", "embed_model": settings.embed_model},
)
```

---

## 9. İndeksleme — Incremental update yok

**Sorun:**
`ingest.py` her çalıştığında tüm repo yeniden chunk'lanıp embed ediliyor.
Büyük repolarda bu pahalı. `_stable_id` deterministik olduğu için
`upsert` aslında idempotent — ama gereksiz embedding hesaplamaları
yapılıyor.

**Çözüm:**
- Mevcut collection'daki ID'leri çek.
- Yeni chunk listesinden, ID'si zaten mevcut olanlar için embedding'i
  atla; sadece eksikleri embed et.
- Silinen dosyalar için: ingest sonrası collection'da olup yeni chunk
  listesinde olmayan ID'leri sil.

---

## 10. İndeksleme — `_split_long_chunk` overlap mantığı satır bazlı

**Sorun:**
Uzun fonksiyonlar `max_chars=3000` ile bölünüyor ve `overlap_lines=4`
satırlık overlap veriliyor. Ancak:
- Karakter sınırına dayalı bölme, satır içinde değil satır sonunda
  yapılıyor → büyük tek satırlı yapılarda (uzun bir SQL string'i) tek
  parça olarak kalabiliyor.
- 4 satır overlap, fonksiyon ortasında bölünmüşse bağlamı korumakta
  yetersiz olabiliyor.

**Çözüm:**
- AST seviyesinde alt-blok bölme (örn. `if`/`for` blokları sınırında bölme)
  cAST makalesinin asıl önerdiği şey — şu anki uygulama `cAST` değil
  düz "AST-aware fonksiyon chunking".
- Minimum efor: overlap'i satır değil token bazlı yap, veya bir önceki
  chunk'ın imzasını (def satırını) sonraki chunk'ın başına eklet.

---

## 11. Prompt — Source numaralandırması metadata içermiyor

**Sorun:**
`build_prompt`'taki context bloğu `[Source 1]\n{document}` şeklinde geçiyor.
Document zaten chunk metadata'sıyla (`Repository: ... Path: ... Symbol: ...`)
formatlanmış olduğu için bilgi orada var. Ama LLM "Source 3'e bakın"
dediğinde kullanıcı için hangi dosya olduğu net değil.

**Çözüm:**
Prompt'ta her kaynak için kısa bir başlık ekle:

```
[Source 1] src/flask/app.py:123-180 Flask.run (function)
<document>
```

Ayrıca prompt'a "Cevabında kullandığın kaynakları [Source N] olarak işaretle"
talimatı koy. Bu hem kullanıcıya hem RAGAS faithfulness değerlendirmesine
yardımcı olur.

---

## 12. Değerlendirme — Path bazlı relevance çok katı

**Sorun:**
`evaluate_item` retrieval başarısını `path in expected_paths` ile ölçüyor.
Ama:
- Aynı fonksiyon birden fazla dosyada yeniden export ediliyorsa (ör.
  `flask/__init__.py` re-export ediyor) doğru cevap yanlış sayılıyor.
- Beklenen path tek bir dosya olsa bile, aynı semantiği taşıyan başka bir
  chunk yanlış sayılıyor.

**Çözüm:**
İki seviyeli relevance:
- **Strict:** path + symbol birebir eşleşme → 1.0
- **Loose:** path eşleşme → 0.5
- **None:** hiçbiri → 0.0
nDCG hesabını graded relevance ile yap; bugünkü binary yerine.

---

## 13. Değerlendirme — Tek seferlik, varyans ölçülmüyor

**Sorun:**
Aynı sorular tek kez çalıştırılıyor. LLM sıcaklığı 0.1 olsa da değişkenlik
var; özellikle judge skorları arasında. Bir koşunun "iyi" çıkıp diğerinin
"kötü" çıkması raporda yanıltıcı olur.

**Çözüm:**
- `--repeats N` parametresi ekle, her soruyu N kez çalıştır.
- Skorların ortalaması + standart sapması raporla.
- Retrieval deterministik olduğu için sadece generation/judge için repeat
  yeterli.

---

## 14. Genel mimari — Sorgu genişletme (query rewriting) yok

**Sorun:**
Kullanıcının sorusu doğrudan embed ediliyor. Doğal dildeki sorular ("Bu
fonksiyon ne yapıyor?") kod chunk'larının dilinden uzak. Kod chunk'ları
`def`, `return`, sembol adları içerir; sorular ise doğal dil.

**Çözüm:**
- LLM ile sorgu genişletme: "Bu soruya cevap verebilecek 3 alternatif arama
  ifadesi üret" → her birini embed et → sonuçları birleştir (multi-query
  retrieval).
- Veya HyDE: soruya hipotetik bir cevap üret, onu embed et — kod
  dokümanları için sıklıkla daha iyi sonuç verir.

---

## 15. Bağımlılıklar — Yol haritası ile MVP requirements ayrımı

**Sorun:**
`roadmap.md` içinde ileriki aşamalar için listelenen bazı paketler MVP'de
kullanılmıyor. Kök `requirements.txt` ise şu an bilinçli olarak küçük
tutuldu:

```
chromadb>=0.5.0
python-dotenv>=1.0.0
tqdm>=4.66.0
```

**Çözüm:**
MVP requirements küçük kalmalı. İleride RAGAS, tree-sitter veya LangChain
gerçekten import edilmeye başlanırsa ayrı aşamada eklenmeli. Sürüm aralıkları
daraltılabilir:

```
chromadb>=0.5.0,<0.6.0
python-dotenv>=1.0.0,<2.0.0
tqdm>=4.66.0,<5.0.0
```

---

## Öncelik sırası

| # | Madde | Etki | Efor |
|---|-------|------|------|
| 1 | Decorator chunk'a dahil | Yüksek | Düşük |
| 2 | Module preamble chunk | Yüksek | Düşük |
| 8 | Embed model uyum denetimi | Yüksek | Düşük |
| 15 | Kullanılmayan paketler | Düşük | Düşük |
| 3 | tests ignore | Orta | Düşük |
| 11 | Source işaretleme | Orta | Düşük |
| 5 | Hibrit retrieval (BM25+RRF) | Yüksek | Orta |
| 7 | Metadata filtreleri | Orta | Düşük |
| 12 | Graded relevance | Orta | Orta |
| 9 | Incremental ingest | Orta | Orta |
| 14 | Query rewriting / HyDE | Yüksek | Orta |
| 10 | Daha akıllı uzun chunk bölme | Orta | Orta |
| 6 | Reranking | Orta | Orta |
| 13 | Repeat'li değerlendirme | Düşük | Düşük |
| 4 | Çoklu dil desteği | Düşük | Yüksek |

Önce 1, 2, 8, 11 ile başlamak en yüksek getiri/efor oranını verir;
ardından 5 (hibrit retrieval) ile IEEE raporundaki katkı hikâyesi
güçlendirilebilir.
