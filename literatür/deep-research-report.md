# GitHub Depo Tabanlı RAG Sistemi İçin Referans Makale Taraması

## Tarama yöntemi

Bu tarama, 2022–2025 aralığındaki ve sizin proje tanımınızla doğrudan ilişkili olan on çalışmayı önceliklendirdi: depo düzeyinde kod anlama ve retrieval, AST/struktur-aware chunking, code-specific embedding, doğal dil sorgusundan kod retrieval, graph tabanlı repository temsil, ve RAG değerlendirme. Seçimde üç ölçüt ağır bastı: teknik derinlik, doğrudan uygulanabilirlik ve IEEE biçiminde eleştirel rapora dönüştürülebilirlik.

## Aday Makaleler Tablosu

| Başlık | Yıl | Yayın yeri | Genel puan |
|---|---:|---|---:|
| cAST: Enhancing Code Retrieval-Augmented Generation with Structural Chunking via Abstract Syntax Tree citeturn1search8 | 2025 | arXiv | **9.3/10** |
| CodeRAG: Finding Relevant and Necessary Knowledge for Retrieval-Augmented Repository-Level Code Completion citeturn25view0turn28view0 | 2025 | EMNLP | **9.2/10** |
| GraphCoder: Enhancing Repository-Level Code Completion via Code Context Graph-based Retrieval and Language Model citeturn13search3turn12view2 | 2024 | ASE | **9.0/10** |
| CoRet: Improved Retriever for Code Editing citeturn21view0turn22view0 | 2025 | ACL Short Papers | **8.8/10** |
| Dataflow-Guided Retrieval Augmentation for Repository-Level Code Completion citeturn30view0turn10view10 | 2024 | ACL Long Papers | **8.7/10** |
| CodexGraph: Bridging Large Language Models and Code Repositories via Code Graph Databases citeturn9view3turn14view1 | 2024 | arXiv | **8.6/10** |
| RepoCoder: Repository-Level Code Completion Through Iterative Retrieval and Generation citeturn8search3turn29view4 | 2023 | EMNLP | **8.4/10** |
| RAGAS: Automated Evaluation of Retrieval Augmented Generation citeturn6search9turn16view5 | 2024 | EACL Demo | **8.3/10** |
| CoReQA: Uncovering Potentials of Language Models in Code Repository Question Answering citeturn7search6turn19view2 | 2025 | arXiv | **7.9/10** |
| UniXcoder: Unified Cross-Modal Pre-training for Code Representation citeturn20view4turn32view0 | 2022 | ACL | **7.7/10** |

## Detaylı Makale Kartları

### cAST

**Temel bilgiler.** Başlık *cAST: Enhancing Code Retrieval-Augmented Generation with Structural Chunking via Abstract Syntax Tree*; yazarlar Yilin Zhang vd.; yıl 2025; yayın yeri arXiv, arXiv:2506.15655. Erişim: urlarXiv 2506.15655turn1search8. citeturn1search8turn15view0

**Teknik özet.** Makale, code RAG hattındaki çoğu çalışmanın retrieval veya generation tarafına odaklanıp chunking’i sabit bir ön işlem gibi ele almasını problem olarak tanımlıyor. Önerdikleri cAST, kodu AST’ye ayrıştırıp büyük düğümleri özyineli biçimde bölüyor, küçük kardeş düğümleri de boyut bütçesine göre birleştiriyor; böylece line-based chunking’in fonksiyonları parçalama ve alakasız parçaları aynı chunk’a sıkıştırma sorununu azaltıyor. Deneyler RepoEval, CrossCodeEval ve SWE-bench Lite üzerinde yapılıyor; retrieval tarafında nDCG, Precision ve Recall, generation tarafında ise Pass@1/Pass@8 ve görev tipine göre match-based ölçüler kullanılıyor. Makale, RepoEval retrieval’de Recall@5’i 4.3 puana kadar ve SWE-bench generation’da Pass@1’i 2.67 puana kadar artırdığını raporluyor. citeturn15view0

**Özgünlük değerlendirmesi.** Çalışmanın asıl katkısı, “chunking stratejisi”ni bağımsız ve ölçülebilir bir araştırma değişkeni haline getirmesi. Bu, sizin proje konunuz açısından çok kıymetli; çünkü repo QA sistemlerinde retrieval kalitesinin önemli bir kısmı vektör modelinden önce, chunk sınırlarında kaybediliyor. Zayıf tarafı, çalışmanın tamamen kod odaklı olmasıdır; README, mimari doküman, wiki veya issue geçmişi gibi heterojen depo içeriği için ayrı bir strateji önermiyor. Ayrıca bu sürüm bir arXiv önbaskısıdır; hakemli konferans baskısı olmaması, raporda metodolojik temkin gerektirir. citeturn15view0

**Bizim projemize uygunluğu.** Bu makale, projenizin **chunking** bileşeniyle birebir örtüşüyor. Doğrudan uygulanabilecek fikir, kaynak kod dosyalarında sabit karakter/line chunk yerine AST-aware recursive chunking kullanmak; README ve dokümantasyonda ise ayrı bir metin chunker ile hibrit indeks tutmak olabilir. Raporda makale, “önemsiz görünen ön işleme kararlarının tüm RAG kalitesini belirlemesi” ekseninde incelenebilir.

**Raporlanabilirlik puanı.** Teknik derinlik: **9/10**; projemizle örtüşme: **10/10**; eleştirilebilirlik: **9/10**; genel öneri puanı: **9.3/10**.

### CodeRAG

**Temel bilgiler.** Başlık *CodeRAG: Finding Relevant and Necessary Knowledge for Retrieval-Augmented Repository-Level Code Completion*; yazarlar Sheng Zhang vd.; yıl 2025; yayın yeri EMNLP 2025. Erişim: urlACL Anthology PDFturn8search1. citeturn25view0turn31view6

**Teknik özet.** Makale üç problemi açık biçimde tarif ediyor: hatalı retrieval query construction, tek kanallı retrieval ve retriever ile code LLM arasındaki amaç uyumsuzluğu. Çözüm olarak CodeRAG; log-probability guided query construction, üç yollu retrieval (sparse/TF-IDF, dense retrieval ve dataflow-guided retrieval) ve BESTFIT adlı preference-aligned reranking katmanını birleştiriyor; ayrıca reranker tercihlerini daha küçük bir modele damıtıyor. Deneyler ReccEval ve CCEval üzerinde, dört farklı code LLM ile yapılıyor; metrikler code match için EM/ES ve identifier match için EM/F1. Qwen2.5-Coder-7B ile ReccEval’de CodeRAG, RepoCoder’ın 34.99 EM skoruna karşı 47.48 EM elde ediyor; CCEval’de de 25.89’a karşı 35.20 EM’e çıkıyor. citeturn28view0turn27view1

**Özgünlük değerlendirmesi.** Çalışmanın en güçlü yanı, hibrit retrieval’i sadece “BM25 + dense” düzeyinde bırakmayıp third path olarak dataflow-guided retrieval eklemesi ve ardından LLM-preference uyumlu reranking ile seçimi rafine etmesi. Bu, sizin tarama başlıklarınız içinde hem repository-level RAG, hem hibrit retrieval, hem de graph/dataflow retrieval temasını tek bir makalede buluşturuyor. Sınırlılığı ise, sistemin oldukça ağır oluşu ve doğal dil QA yerine repository-level completion odaklı olması; ayrıca maliyet analizinde query construction ve dataflow path’in belirgin darboğaz olduğu açıkça görülüyor. citeturn25view0turn26view5turn26view6turn26view7turn27view4

**Bizim projemize uygunluğu.** Bu makale, projenizin **retrieval orchestration + reranking** katmanına en güçlü referanslardan biridir. Özellikle doğal dil sorularını birden çok retrieval yoluna bölen bir sistem kurmak, sonra bunları bir cross-encoder ya da küçük reranker ile yeniden sıralamak için iyi bir karşılaştırma tabanı sunar. Raporda “tek bir retrieval paradigması repo düzeyi görevlerde neden yetmez?” sorusu üzerinden ele alınabilir.

**Raporlanabilirlik puanı.** Teknik derinlik: **10/10**; projemizle örtüşme: **9/10**; eleştirilebilirlik: **8/10**; genel öneri puanı: **9.2/10**.

### GraphCoder

**Temel bilgiler.** Başlık *GraphCoder: Enhancing Repository-Level Code Completion via Code Context Graph-based Retrieval and Language Model*; yazarlar Wei Liu vd.; yıl 2024; yayın yeri 2024 39th IEEE/ACM International Conference on Automated Software Engineering. Erişim: urlACM DOI sayfasıturn13search1. citeturn13search3turn13search0

**Teknik özet.** GraphCoder, repository-level completion için sequence-based context yerine code context graph kullanıyor. Bu graph; control flow, control dependence ve data dependence bilgilerini içeren CCG üzerinden completion hedefinin bağlamını daha yapısal biçimde temsil ediyor ve coarse-to-fine retrieval ile ilgili snippet’leri seçiyor. Değerlendirme, RepoEval-Updated adlı güncellenmiş veri kümesi üzerinde yapılıyor; bu set 20 repository’den toplam 8.000 görev içeriyor ve Python ile Java’yı kapsıyor. Kullanılan metrikler code match için EM/ES, identifier match için EM/F1 ve ayrıca retrieval time/storage overhead. Makale, baseline RAG yöntemlerine karşı ortalama +6.06 code-match EM ve +6.23 identifier-match EM artışı raporluyor. citeturn12view1turn12view2turn12view3turn12view5turn12view6turn12view7

**Özgünlük değerlendirmesi.** Makalenin özgünlüğü, retrieval’i “hangi metin parçası benzer?” sorusundan “hangi yapısal bağlam completion hedefiyle ilişkili?” sorusuna çevirmesidir. Ablation sonuçları da CCG içinde CFG’nin en kritik bileşen olduğunu gösteriyor; bu, rapor yazımı açısından iyi bir tartışma zemini sağlar. Zayıf yanı, girişin doğal dil soru değil, eksik kod bağlamı olmasıdır; dolayısıyla bu makaleyi sizin QA sisteminize uyarlarken doğal dil soru → graph traversal eşlemesi ayrıca tasarlanmalıdır. citeturn12view3turn12view5

**Bizim projemize uygunluğu.** Bu çalışma, projenizin **graph-based retrieval** ve **repo structure modeling** tarafıyla doğrudan örtüşüyor. Özellikle module/class/function/call ilişki katmanlarını ayrı graph indeksler olarak tutma fikri, “Authentication nasıl çalışıyor?” gibi çok dosyalı sorularda yararlı olur. Rapor, yapı-temelli retrieval ile embedding-temelli retrieval’in kıyaslandığı bir eksende kurulabilir.

**Raporlanabilirlik puanı.** Teknik derinlik: **9/10**; projemizle örtüşme: **9/10**; eleştirilebilirlik: **9/10**; genel öneri puanı: **9.0/10**.

### CoRet

**Temel bilgiler.** Başlık *CoRet: Improved Retriever for Code Editing*; yazarlar Fabio Fehr vd.; yıl 2025; yayın yeri ACL 2025 Short Papers. Erişim: urlACL Anthology PDFturn8search12. citeturn21view0turn31view4

**Teknik özet.** CoRet, doğal dilde yazılmış code-editing sorgularından repository içinden ilgili code chunk’larını çekmek için eğitilmiş dense retriever’dır. Model; code semantics, repository hierarchy ve call graph bağlamını birlikte kullanır; ayrıca klasik contrastive loss yerine repository-level retrieval’e özel likelihood tabanlı bir kayıp tanımlar. Eğitim/veri kurulumu SWE-bench ve Long Code Arena bug localisation görevlerine dayanır; metrikler recall@k, MRR ve tüm gerekli chunk’ların gelip gelmediğini ölçen Perfect-Recall@k’dır. Makale, mevcut modellere kıyasla retrieval recall’da en az 15 yüzde puanı ilerleme ve özellikle SWE-bench Verified’de recall@5’te CodeSage Small’a karşı %52.9 göreli artış rapor ediyor. citeturn21view0turn22view0turn22view1turn22view3turn22view5turn22view6

**Özgünlük değerlendirmesi.** Bu makalenin farkı, “natural language query → repository chunk retrieval” problemini başlı başına optimize etmesi. Bu yönüyle, completion tabanlı makalelerden daha doğrudan QA sistemlerine bağlanır. Sınırlılığı ise end-to-end generation veya answer faithfulness tarafını hiç kapsamaması; yani CoRet güçlü bir retriever makalesidir, tam bir repo QA mimarisi makalesi değildir. citeturn21view0turn22view5

**Bizim projemize uygunluğu.** Projenizin **embedding/retrieval** modülü için çok iyi bir adaydır. Eğer doğal dil soru embeddings’i ile repo chunk embeddings’ini aynı uzaya almak ve call graph komşularını chunk temsilinin içine gömmek isterseniz, CoRet çok uygulanabilir bir karşılaştırma noktasıdır. Raporda “semantic retrieval tek başına yetiyor mu, yoksa repository structure bias şart mı?” diye tartışılabilir.

**Raporlanabilirlik puanı.** Teknik derinlik: **9/10**; projemizle örtüşme: **9/10**; eleştirilebilirlik: **8/10**; genel öneri puanı: **8.8/10**.

### Dataflow-Guided Retrieval Augmentation for Repository-Level Code Completion

**Temel bilgiler.** Başlık *Dataflow-Guided Retrieval Augmentation for Repository-Level Code Completion*; yazarlar Wei Cheng vd.; yıl 2024; yayın yeri ACL 2024 Long Papers. Erişim: urlACL Anthology PDFturn8search8. citeturn30view0

**Teknik özet.** Bu çalışma, DRACO adlı yöntemi öneriyor. DRACO, repository’yi code entities’e ayırıp type-sensitive dataflow analysis ile repo-specific context graph kuruyor; completion tetiklendiğinde unfinished koddan fine-grained import/data dependency çıkarıp ilgili background knowledge’ı buradan topluyor. Deneyler CrossCodeEval ve yazarların oluşturduğu ReccEval üzerinde yapılıyor; metrikler code match için EM/ES, identifier match için ID.EM/F1 ve gerçek zamanlı kullanılabilirlik için prompt generation time. Makalenin rapor ettiği ortalama kazanım, ikinci en iyi yöntem olan RepoCoder’a karşı +3.43 EM, +3.27 identifier F1 ve prompt generation time’da yaklaşık 100 kat iyileşmedir. citeturn30view0turn10view10turn11view0turn11view1turn11view2turn11view3turn11view4

**Özgünlük değerlendirmesi.** DRACO’nun katkısı, lexical similarity yerine program veri akışını retrieval sinyali haline çevirmesidir. Bu, surface text’e dayalı code retrieval’in sakat kaldığı noktalarda güçlüdür. Ancak sistem Python merkezlidir ve makalenin kendisi de yöntemin başka dillere geçişte uyarlama gerektirdiğini kabul eder; ayrıca doğal dil QA değil, current-line completion odaklıdır. citeturn30view0turn11view4

**Bizim projemize uygunluğu.** Projenizin **retrieval boosting** katmanı için çok değerlidir. Özellikle “Bu fonksiyonun dönen nesnesi nerede tanımlı?” gibi dependency ağırlıklı sorularda embedding retrieval yanında dataflow-assisted retrieval ikinci kanal olarak denenebilir. Raporda “semantic benzerlik ile program semantiği arasındaki fark” üzerinden okunabilir.

**Raporlanabilirlik puanı.** Teknik derinlik: **9/10**; projemizle örtüşme: **8/10**; eleştirilebilirlik: **8/10**; genel öneri puanı: **8.7/10**.

### CodexGraph

**Temel bilgiler.** Başlık *CodexGraph: Bridging Large Language Models and Code Repositories via Code Graph Databases*; yazarlar makalede çok yazarlı ekip; yıl 2024; yayın yeri arXiv, arXiv:2408.03910. Erişim: urlarXiv 2408.03910turn0search5. citeturn9view3turn14view3

**Teknik özet.** CodexGraph, repository ile LLM arasına graph database arayüzü koyuyor. Statik analizle task-agnostic schema üzerinden code graph çıkarıyor; düğümler module/class/function gibi sembolleri, kenarlar ise CONTAINS/INHERITS/USES gibi ilişkileri taşıyor. Uygulamada graph database olarak urlNeo4jhttps://neo4j.com ve Cypher kullanılıyor. Değerlendirme CrossCodeEval Lite, SWE-bench Lite ve EvoCodeBench üzerinde; metrikler CrossCodeEval için EM/ES/ID-F1, SWE-bench için Pass@1 ve EvoCodeBench için Recall@1. GPT-4o omurgasında CodexGraph, CrossCodeEval Lite ve EvoCodeBench’de temel RACG baselines’larını geçiyor; fakat token maliyeti BM25 ve AutoCodeRover’a kıyasla daha yüksek kalıyor. citeturn9view3turn14view1turn14view2turn14view3turn14view5

**Özgünlük değerlendirmesi.** Makalenin farkı, retrieval’i doğrudan graph query problemine dönüştürmesi ve çok-adımlı reasoning’i repository graph üstüne taşımasıdır. Bu, klasik vector search’ün ötesinde güçlü bir tasarım önerir. Zayıf yanı, agentic döngü nedeniyle token/latency maliyetinin yüksek olması ve bazı benchmark alt kümelerinde bellek/ortam sorunları yaşanmasıdır. Ayrıca hâlâ preprint statüsündedir. citeturn14view1turn14view2

**Bizim projemize uygunluğu.** Projenizin **ileri seviye repo navigation** sürümü için çok uygun; ancak ilk prototip için gereğinden ağırdır. Eğer raporda “neden sadece vector DB bazen yetmez?” sorusuna güçlü bir mimari cevap vermek istiyorsanız iyi adaydır.

**Raporlanabilirlik puanı.** Teknik derinlik: **9/10**; projemizle örtüşme: **8/10**; eleştirilebilirlik: **8/10**; genel öneri puanı: **8.6/10**.

### RepoCoder

**Temel bilgiler.** Başlık *RepoCoder: Repository-Level Code Completion Through Iterative Retrieval and Generation*; yazarlar Fengji Zhang vd.; yıl 2023; yayın yeri EMNLP 2023. Erişim: urlACL Anthology PDFturn8search3. citeturn31view0

**Teknik özet.** RepoCoder, repo-level completion için yinelemeli retrieval-generation döngüsü kuran erken ve etkili bir baseline’dır. Unfinished code ile retrieval başlatılıyor, ilk nesil completion çıktısı daha sonra ikinci retrieval sorgusunu güçlendiriyor ve bu süreç birkaç iterasyonla completion hedefiyle retrieval context arasındaki boşluğu kapatıyor. Makale ayrıca RepoEval benchmark’ını öneriyor; bu benchmark line, API invocation ve function body olmak üzere üç completion granülaritesini kapsıyor ve function-body değerlendirmesinde similarity yerine repository içi unit test’leri kullanıyor. Metrikler EM/ES ve function-body için execution-based pass rate’tir; makale tüm boyutlarda In-File baseline’a göre 10 puanın üzerinde EM ve 8 puanın üzerinde ES kazanımı rapor eder. Ayrıca yoğun retriever olarak UniXcoder denenmiş, fakat bu kurulumda basit sparse retriever ile benzer sonuçlar gözlenmiştir. citeturn29view0turn29view1turn29view2turn29view3turn29view4turn29view5

**Özgünlük değerlendirmesi.** RepoCoder’ın asıl tarihsel değeri, repository-level RAG için güçlü ve sade bir kurucu baseline olmasıdır. İteratif retrieval fikri daha sonra gelen birçok makaleye temel oluşturur. Zayıf tarafı, retrieval’in hâlâ büyük ölçüde text-similarity mantığına dayanması ve structural/code-semantic sinyalleri yeterince kullanmamasıdır; yeni nesil çalışmaların çoğu tam da bu boşluk üstüne kurulmuştur. citeturn31view0turn29view4

**Bizim projemize uygunluğu.** Bu makale, projenizin **baseline system** kısmı için gereklidir. Literatür raporunda “basit ama güçlü başlangıç noktası” olarak ele alıp sonraki yöntemleri onun üstünə kurmak en temiz anlatıyı verir.

**Raporlanabilirlik puanı.** Teknik derinlik: **8/10**; projemizle örtüşme: **8/10**; eleştirilebilirlik: **9/10**; genel öneri puanı: **8.4/10**.

### RAGAS

**Temel bilgiler.** Başlık *RAGAS: Automated Evaluation of Retrieval Augmented Generation*; yazarlar Shahul Es vd.; yıl 2024; yayın yeri EACL 2024 Demo; erken sürümü arXiv:2309.15217. Erişim: urlEACL Demo kaydıturn6search9. citeturn9view5turn20view?

**Teknik özet.** RAGAS, referans cevaba ihtiyaç duymadan RAG boru hatlarını değerlendirmeyi amaçlıyor. Çalışma üç ana kalite boyutu öneriyor: faithfulness, answer relevance ve context relevance; bunları LLM ve embedding tabanlı yardımcı alt adımlarla ölçüyor. Değerlendirme için WikiEval adlı insan anotasyonlu veri kümesi oluşturuluyor ve RAGAS metriklerinin insan yargısıyla uyumu ölçülüyor. Sonuçlar, faithfulness için 0.95, answer relevance için 0.78 ve context relevance için 0.70 doğruluk ile iki GPT tabanlı baseline’dan daha iyi hizalanma gösteriyor. citeturn9view5turn16view1turn16view2turn16view4turn16view5

**Özgünlük değerlendirmesi.** Makalenin kuvveti, RAG değerlendirmesini retrieval ve generation bileşenlerine ayırması ve ground-truth bağımlılığını azaltmasıdır. Ancak zayıf yanı, değerlendirme sinyallerinin LLM-judge kalitesine bağlı olmasıdır; nitekim daha sonraki ARES çalışması, domain-adaptive judge ve PPI ile RAGAS’a göre daha iyi sıralama doğruluğu ve güven aralıkları rapor etmiştir. Bu yüzden RAGAS, başlangıç noktası olarak çok iyi; nihai değerlendirme standardı olarak tek başına yeterli olmayabilir. citeturn16view5turn17view2turn17view4turn17view7

**Bizim projemize uygunluğu.** Projenizin **değerlendirme** katmanı için doğrudan uygundur. Faithfulness ve context relevance benzeri ölçüler, repo QA çıktılarında “cevap doğru mu?” kadar “retrieved context gerçekten işe yarıyor mu?” sorusunu da görünür kılar. Raporda bir metodoloji eleştirisi başlığı altında çok rahat işlenir.

**Raporlanabilirlik puanı.** Teknik derinlik: **8/10**; projemizle örtüşme: **8/10**; eleştirilebilirlik: **9/10**; genel öneri puanı: **8.3/10**.

### CoReQA

**Temel bilgiler.** Başlık *CoReQA: Uncovering Potentials of Language Models in Code Repository Question Answering*; yazarlar Chen vd.; yıl 2025; yayın yeri arXiv, arXiv:2501.03447. Erişim: urlarXiv 2501.03447turn7search6. citeturn7search6turn19view0

**Teknik özet.** CoReQA, repository-level question answering için hazırlanmış bir benchmark’tır. Sorular gerçek dünya issue ve comment geçmişlerinden toplanmış; veri 176 popüler repository ve dört programlama dili üstünden inşa edilmiştir. Makale, klasik BLEU tarzı ölçümlerin kodlu cevaplar için yetersiz olduğunu savunur ve beş boyutlu LLM-as-a-judge değerlendirme çerçevesi kurar; ayrıca kısa bağlam + retrieval ve uzun bağlam modellerini karşılaştırır. Sonuçlar, repository-level QA’nin LLM’ler için hâlâ zor olduğunu, retrieval verilse bile performansın sınırlı kaldığını gösterir. citeturn19view0turn19view1turn19view2turn19view3turn19view6

**Özgünlük değerlendirmesi.** Gücü, doğrudan sizin kullanım senaryonuza benzeyen “repository question answering” problemini benchmarklaştırmasıdır. En önemli sınırlılığı ise tek başına yeni bir retrieval mimarisi önermemesi; ayrıca çalışma tek-turn ile sınırlıdır ve değerlendirme LLM-as-a-judge’e dayanır. Yine de, QA sistemi yazan bir ekip için çok yararlı bir “hangi sorular gerçekten zor?” aynası sunar. citeturn19view2turn19view6

**Bizim projemize uygunluğu.** Bu makale, projenizin **QA benchmark ve hata analizi** bölümüyle en çok örtüşen adaydır. Raporu mimari inceleme yerine değerlendirme ve problem tanımı merkezli kurmak isteyen biri için iyi seçimdir; fakat yöntem yeniliği daha düşüktür.

**Raporlanabilirlik puanı.** Teknik derinlik: **7/10**; projemizle örtüşme: **8/10**; eleştirilebilirlik: **9/10**; genel öneri puanı: **7.9/10**.

### UniXcoder

**Temel bilgiler.** Başlık *UniXcoder: Unified Cross-Modal Pre-training for Code Representation*; yazarlar Daya Guo vd.; yıl 2022; yayın yeri ACL 2022. Erişim: urlACL Anthology kaydıturn2search2. citeturn20view4turn32view0

**Teknik özet.** UniXcoder, hem kod anlama hem üretim görevlerini desteklemek için unified cross-modal pretraining önerir. Model, prefix adapters ve mask attention ile encoder-decoder/decoder-only davranışlarını kontrol eder; kod yorumları ve AST bilgisini aynı temsil uzayına taşır; ayrıca AST’yi tüm yapısal bilgiyi koruyan sequence formuna dönüştürür. Makale clone detection, code search, code summarization, code generation ve code completion dahil beş görev ve dokuz veri kümesi üzerinde değerlendirme yaptığını; ayrıca CodeNet’ten türetilen zero-shot code-to-code search görevini eklediğini rapor eder. Sonuç, çoğu görevde SoTA düzeyidir. citeturn20view4turn20view5turn32view0

**Özgünlük değerlendirmesi.** Bu çalışma doğrudan repo QA sistemi kurmaz; fakat code embedding ve code representation tarafında temel bir referanstır. Özgün yanı, code comment + AST’yi representation learning içinde birleştirmesidir. Sınırlılığı ise contemporary repository-level RAG makalelerine göre daha eski olması ve doğrudan repository-scale retrieval benchmarking sunmamasıdır. Yine de embedding katmanı tartışılacaksa, literatürsel dayanak olarak güçlüdür. citeturn32view0turn20view4

**Bizim projemize uygunluğu.** Projenizin **embedding modeli seçimi** kısmında, klasik text embedding yerine code-aware encoder kullanmanın neden mantıklı olabileceğini temellendirmek için uygundur. Raporda ana inceleme makalesi olmaktan çok, karşılaştırmalı related work dayanağı olarak daha işlevseldir.

**Raporlanabilirlik puanı.** Teknik derinlik: **8/10**; projemizle örtüşme: **7/10**; eleştirilebilirlik: **7/10**; genel öneri puanı: **7.7/10**.

## Nihai öneri

En yüksek puanlı üç aday, **cAST**, **CodeRAG** ve **GraphCoder** oldu. Bu üçlü arasında fark şu şekilde okunmalı: cAST, sizin sisteminizde doğrudan değiştirebileceğiniz en kritik ön işleme kararını —chunking— araştırma nesnesi haline getiriyor; CodeRAG, retrieval orchestration ve reranking’i en bütünlüklü biçimde ele alıyor; GraphCoder ise graph-based repository modeling’i en temiz şekilde sistemleştiriyor. cAST’ın katkısı daha lokal ama projenize en doğrudan uygulanabilir; CodeRAG daha “tam sistem” ama completion ağırlıklı ve maliyetli; GraphCoder ise yapısal retrieval için çok güçlü ama doğal dil QA sorusuna doğrudan kurulmamış. citeturn15view0turn28view0turn12view2turn12view3

**Seçilmesi gereken makale:** **cAST**. Gerekçe, sizin proje tanımınızda başarıyı belirleyen ilk darboğazın embedding modeli değil, **chunk sınırları** olmasıdır. Kullanıcı “Bu fonksiyon ne yapıyor?” diye sorduğunda, retrieval başarısızlığının önemli bir kısmı vektör modelinden önce, fonksiyonların ve sınıfların yanlış bölünmesinden kaynaklanır; cAST tam olarak bu problemi hedef alır ve RepoEval, CrossCodeEval ve SWE-bench Lite üzerinde hem retrieval hem generation iyileşmesi gösterir. Raporlanabilirlik açısından da çok güçlüdür; çünkü açık bir hipotezi, somut bir algoritması, çok net bir karşılaştırma ekseni ve bariz sınırlılıkları vardır. citeturn15view0

**İnceleme raporunda ele alınması gereken açı:** Makaleyi “chunking, RAG’de ikinci sınıf bir mühendislik kararı değil, birincil yöntemsel değişkendir” teziyle ele almak gerekir. Ardından şu eleştirel genişletmeyi yapmak en doğru hat olur: cAST kaynak kod için iyi çalışıyor, ama gerçek repository QA yalnızca koddan oluşmaz; README, kurulum notları, mimari açıklamalar ve issue yorumları da bağlamın parçasıdır. Bu nedenle sizin projeniz, cAST’ın syntax-aware code chunking yaklaşımını, dokümanlar için document-aware/hiyerarşik chunking ile birleştiren hibrit bir tasarım önermelidir. citeturn15view0

**Raporun ana argümanı:** *“Sabit uzunluklu line-based chunking, repository-level QA’de semantik bütünlüğü bozduğu için retrieval kalitesini düşürür; cAST bu sorunu AST-aware chunking ile anlamlı biçimde azaltır, fakat heterojen repo içeriğini kapsamaması nedeniyle bizim sistemde code-aware + document-aware hibrit chunking gereklidir.”*

**IEEE formatında odaklanılması gereken bölümler** şöyle olmalı:  
- **Introduction**: repository-level QA problemini ve neden klasik line-based chunking’in yetersiz kaldığını tanımlayın.  
- **Related Work**: RepoCoder, DRACO, GraphCoder ve CodeRAG’i retrieval tarafında; UniXcoder’ı embedding tarafında; RAGAS’ı değerlendirme tarafında konumlandırın. citeturn29view4turn30view0turn12view2turn28view0turn32view0turn16view5  
- **Paper Overview**: cAST’ın AST parse, recursive split, sibling-merge ve chunk-size metric tasarımını açık ve çizim destekli anlatın. citeturn15view0  
- **Experimental Analysis**: RepoEval, CrossCodeEval ve SWE-bench Lite kurulumunu; retrieval ve generation metriklerini; paper’ın güçlü ve zayıf sonuçlarını bölüm bölüm açın. citeturn15view0  
- **Critical Discussion**: çalışmanın kod dışı içerikleri dışarıda bırakmasını, AST parser bağımlılığını ve preprint statüsünü eleştirin. Bu bölüm raporun en yüksek puan getirecek kısmıdır.  
- **Adaptation to Our System**: kaynak kod için cAST, README/dokümantasyon için ayrı chunker, ardından dense + lexical retrieval ve son aşamada faithfulness tabanlı değerlendirme önerin; burada RAGAS başlangıç seti olarak, daha sıkı model-judge kurguları için ARES ikincil referans olarak anılabilir. citeturn16view5turn17view2turn17view4  
- **Conclusion**: makalenin katkısını teslim edip, repo QA bağlamında hangi tasarım boşluğunu sizin sisteminizin kapattığını netleştirin.

**Kısa karar cümlesi:** Eğer ders/proje rubriği hakemli konferans makalesi şartı koymuyorsa, **cAST** en iyi seçimdir. Eğer “mutlaka hakemli venue” şartı varsa, ikinci tercih olarak **CodeRAG** seçilmelidir; çünkü hibrit retrieval + reranking tasarımı bakımından en dolu sistem makalesi odur. citeturn15view0turn28view0

**Açık sınırlılıklar.** Bu taramada bazı adaylar —özellikle cAST, CodexGraph ve CoReQA— arXiv önbaskısıdır; dolayısıyla hakemli sürüm beklentisi varsa ayrıca filtrelenmelidir. Ayrıca bazı makaleler completion odaklıdır; bunların QA sistemine uyarlanması, makalenin kendi deneysel kapsamının ötesinde ek tasarım kararı gerektirir. citeturn15view0turn14view1turn19view2