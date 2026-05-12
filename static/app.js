const form = document.querySelector("#ask-form");
const question = document.querySelector("#question");
const answer = document.querySelector("#answer");
const sources = document.querySelector("#sources");
const statusText = document.querySelector("#status");
const sourceCount = document.querySelector("#source-count");
const submit = document.querySelector(".primary");

document.querySelectorAll("[data-question]").forEach((button) => {
  button.addEventListener("click", () => {
    question.value = button.dataset.question;
    question.focus();
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    question: question.value.trim(),
    retrieval: document.querySelector("#retrieval").value,
    top_k: Number(document.querySelector("#top-k").value),
    chunk_type: document.querySelector("#chunk-type").value,
    repo: document.querySelector("#repo").value.trim(),
  };

  if (!payload.question) {
    answer.textContent = "Soru bos olamaz.";
    answer.classList.remove("empty");
    return;
  }

  setLoading(true);
  answer.textContent = "";
  sources.innerHTML = "";
  sourceCount.textContent = "0";

  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Istek basarisiz oldu.");
    }

    answer.textContent = data.answer;
    answer.classList.remove("empty");
    renderSources(data.sources || []);
    statusText.textContent = "Tamamlandi";
  } catch (error) {
    answer.textContent = error.message;
    answer.classList.remove("empty");
    statusText.textContent = "Hata";
  } finally {
    setLoading(false);
  }
});

function setLoading(isLoading) {
  submit.disabled = isLoading;
  statusText.textContent = isLoading ? "Cevap uretiliyor..." : statusText.textContent;
}

function renderSources(items) {
  sourceCount.textContent = String(items.length);
  sources.innerHTML = items
    .map((item) => {
      const score = item.rrf_score ? `RRF ${Number(item.rrf_score).toFixed(6)}` : "";
      const distance = item.distance !== null && item.distance !== undefined ? `distance ${Number(item.distance).toFixed(4)}` : "";
      const extra = [score, distance].filter(Boolean).join(" · ");
      return `
        <article class="source">
          <div class="source-title">
            <strong>[Source ${item.index}] ${escapeHtml(item.symbol)}</strong>
            <span class="badge ${escapeHtml(item.chunk_type)}">${escapeHtml(item.chunk_type)}</span>
          </div>
          <div class="source-meta">${escapeHtml(item.path)}:${item.start_line}-${item.end_line}${extra ? " · " + escapeHtml(extra) : ""}</div>
          <pre>${escapeHtml(item.preview)}</pre>
        </article>
      `;
    })
    .join("");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
