const API_URL = "http://127.0.0.1:8000";

const uploadBtn = document.getElementById("uploadBtn");
const analyzeBtn = document.getElementById("analyzeBtn");
const fileInput = document.getElementById("files");
const jobSelect = document.getElementById("vaga");
const rankingDiv = document.getElementById("ranking");

uploadBtn.addEventListener("click", async () => {
  const files = fileInput.files;
  if (!files.length) return alert("Selecione pelo menos um currículo!");

  const formData = new FormData();
  for (const f of files) formData.append("files", f);

  try {
    const res = await fetch(`${API_URL}/upload`, { method: "POST", body: formData });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      return alert(`❌ Erro no envio: ${err.detail || res.statusText}`);
    }
    alert("✅ Currículos enviados!");
  } catch {
    alert("❌ Não foi possível conectar ao servidor.");
  }
});

analyzeBtn.addEventListener("click", async () => {
  const vaga = jobSelect.value;
  if (!vaga) return alert("Selecione uma vaga!");

  try {
    const res = await fetch(`${API_URL}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_description: vaga }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      return alert(`❌ Erro na análise: ${err.detail || res.statusText}`);
    }
    const data = await res.json();
    showRanking(data.ranking || [], vaga);
  } catch {
    alert("❌ Não foi possível conectar ao servidor.");
  }
});

function showRanking(ranking, vaga) {
  rankingDiv.replaceChildren();

  const heading = document.createElement("h3");
  heading.textContent = `📊 Ranking para ${vaga}`;
  rankingDiv.appendChild(heading);

  if (!ranking.length) {
    const empty = document.createElement("p");
    empty.textContent = "Nenhum currículo encontrado para análise. Faça o upload primeiro.";
    rankingDiv.appendChild(empty);
    return;
  }

  ranking.forEach((r, i) => {
    const item = document.createElement("div");

    const title = document.createElement("strong");
    title.textContent = `${i + 1}. ${r.filename}`;

    const br = document.createElement("br");
    const label = document.createTextNode("Compatibilidade: ");
    const score = document.createElement("b");
    score.textContent = `${(r.score * 100).toFixed(1)}%`;

    item.append(title, br, label, score);
    rankingDiv.appendChild(item);
  });
}
