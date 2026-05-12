# GitHub RAG Assistant

GitHub repository'leri uzerinde calisan lokal RAG soru-cevap asistani. Proje, bir repository'yi chunk'lara ayirir, Ollama ile embedding uretir, ChromaDB'ye kaydeder ve CLI veya Flask web arayuzu uzerinden kaynakli cevaplar verir.

![GitHub RAG Assistant web demo](docs/screenshots/web-demo.png)

## Ozellikler

- Local veya uzak GitHub repository indeksleme
- Python kodu icin AST tabanli class/function/method chunk'lama
- Markdown, reStructuredText ve text dosyalari icin dokuman chunk'lama
- ChromaDB ile kalici vektor veritabani
- Dense ve hybrid retrieval secenekleri
- Ollama tabanli lokal embedding ve LLM cevabi
- Kaynak satir araliklarini gosteren CLI ve web arayuzu
- Retrieval ve cevap kalitesi icin eval scriptleri

## Teknolojiler

- Python
- Flask
- ChromaDB
- Ollama
- `nomic-embed-text`
- `qwen3:14b`

## Gereksinimler

- Python 3.11+
- Git
- Ollama

Ollama kurulduktan sonra gerekli modelleri indirin:

```powershell
ollama pull nomic-embed-text
ollama pull qwen3:14b
```

Ollama servisinin calistigindan emin olun. Cogu kurulumda otomatik baslar; gerekirse:

```powershell
ollama serve
```

## Kurulum

```powershell
git clone https://github.com/tursuntalha/github-rag-assistant.git
cd github-rag-assistant

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

macOS/Linux icin sanal ortam aktivasyonu:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

## Repository Indeksleme

Uzak bir GitHub repository'sini otomatik klonlayip indekslemek icin:

```powershell
python -m src.ingest https://github.com/pallets/flask.git --name flask --reset
```

Yereldeki bir repository'yi indekslemek icin:

```powershell
python -m src.ingest repos/flask --name flask --reset
```

Test ve ornek klasorlerini de dahil etmek isterseniz:

```powershell
python -m src.ingest repos/flask --name flask --reset --include-tests --include-examples
```

Bu islem sonunda embedding'ler `vectordb/` altinda saklanir. Bu klasor lokal calisma ciktisidir ve Git'e eklenmez.

## CLI ile Soru Sorma

```powershell
python -m src.query "Flask config sistemi nasil calisiyor?" --top-k 5 --retrieval hybrid
```

Getirilen kaynak chunk'lari cevap oncesinde gormek icin:

```powershell
python -m src.query "Blueprint nasil kaydediliyor?" --top-k 5 --retrieval hybrid --show-context
```

Repository veya chunk tipi filtrelemek icin:

```powershell
python -m src.query "Config nasil calisir?" --repo flask --chunk-type doc
```

## Web Arayuzu

Once repository'yi indeksleyin, sonra Flask demo uygulamasini baslatin:

```powershell
$env:PORT="5000"
python demo_app.py
```

Tarayicida acin:

```text
http://127.0.0.1:5000
```

Arayuzden retrieval modu, `top-k`, chunk tipi ve repo filtresi secilebilir. Cevaplar, kullanilan kaynak dosya ve satir araliklariyla birlikte gosterilir.

## Degerlendirme

Dense retrieval sonucu almak icin:

```powershell
python -m src.evaluate --top-k 5 --retrieval dense --output evaluation/retrieval_dense_results.json
```

Hybrid retrieval sonucu almak icin:

```powershell
python -m src.evaluate --top-k 5 --retrieval hybrid --output evaluation/retrieval_hybrid_results.json
```

LLM cevap uretimi ve judge ile tam eval calistirmak icin:

```powershell
python -m src.evaluate --top-k 5 --retrieval hybrid --generate --judge --output evaluation/full_hybrid_results.json
```

Detayli raporlar:

- `reports/evaluation_report.md`
- `reports/final_project_report.md`

## Ortam Degiskenleri

`.env.example` dosyasindaki varsayilanlar:

| Degisken | Aciklama | Varsayilan |
| --- | --- | --- |
| `OLLAMA_BASE_URL` | Ollama API adresi | `http://localhost:11434` |
| `OLLAMA_EMBED_MODEL` | Embedding modeli | `nomic-embed-text` |
| `OLLAMA_LLM_MODEL` | Cevap ureten model | `qwen3:14b` |
| `CHROMA_PATH` | ChromaDB klasoru | `./vectordb` |
| `CHROMA_COLLECTION` | Chroma collection adi | `github_repo_rag` |

## Proje Yapisi

```text
.
├── demo_app.py              # Flask web demo
├── src/
│   ├── ingest.py            # Repository indeksleme
│   ├── query.py             # CLI soru-cevap
│   ├── evaluate.py          # Eval pipeline
│   ├── retrieval.py         # Dense / hybrid retrieval
│   ├── chunker.py           # Kod ve dokuman chunk'lama
│   ├── embedder.py          # Ollama embedding istemcisi
│   ├── llm.py               # Ollama LLM istemcisi
│   └── vectorstore.py       # ChromaDB wrapper
├── templates/               # Flask HTML template
├── static/                  # CSS ve JavaScript
├── data/                    # Eval soru seti
├── reports/                 # Teknik raporlar
└── docs/screenshots/        # README gorselleri
```

## GitHub'a Yukleme

Bu repository ilk kez yuklenecekse:

```powershell
git init
git branch -M main
git remote add origin https://github.com/tursuntalha/github-rag-assistant.git
git add .
git commit -m "Initial commit"
git push -u origin main
```

`repos/`, `vectordb/`, `.env`, loglar ve Python cache dosyalari `.gitignore` ile disarida birakilir.
