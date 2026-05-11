const addFaqForm = document.getElementById("add-faq-form");
const uploadForm = document.getElementById("upload-form");
const csvInput = document.getElementById("csv-file");

if (addFaqForm) {
  addFaqForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const question = document.getElementById("question").value.trim();
    const answer = document.getElementById("answer").value.trim();

    const response = await fetch("/api/admin/faqs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, answer }),
    });

    if (response.ok) {
      window.location.reload();
    } else {
      const data = await response.json();
      alert(data.error || "Failed to add FAQ.");
    }
  });
}

if (uploadForm) {
  uploadForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!csvInput.files.length) return;

    const formData = new FormData();
    formData.append("file", csvInput.files[0]);

    const response = await fetch("/api/admin/upload", {
      method: "POST",
      body: formData,
    });

    if (response.ok) {
      window.location.reload();
    } else {
      const data = await response.json();
      alert(data.error || "CSV upload failed.");
    }
  });
}

async function deleteFaq(index) {
  const response = await fetch(`/api/admin/faqs/${index}`, {
    method: "DELETE",
  });
  if (response.ok) {
    window.location.reload();
  } else {
    const data = await response.json();
    alert(data.error || "Failed to delete FAQ.");
  }
}

window.deleteFaq = deleteFaq;
