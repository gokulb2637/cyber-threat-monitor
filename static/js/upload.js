document.addEventListener("DOMContentLoaded", function () {
  const dropZone = document.getElementById("drop-zone");
  const fileInput = document.getElementById("log-file-input");
  const filePreview = document.getElementById("file-preview");
  const fileNameEl = document.getElementById("file-name");
  const fileSizeEl = document.getElementById("file-size");
  const uploadForm = document.getElementById("upload-form");
  const uploadProgress = document.getElementById("upload-progress");
  const progressBar = document.getElementById("progress-bar");
  const submitBtn = document.getElementById("submit-upload-btn");

  if (!dropZone || !fileInput) return;

  // Click zone triggers file dialog
  dropZone.addEventListener("click", () => fileInput.click());

  // Drag over / leave effects
  ["dragenter", "dragover"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropZone.classList.add("drop-zone-active");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    dropZone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropZone.classList.remove("drop-zone-active");
    });
  });

  // Handle drop
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropZone.classList.remove("drop-zone-active");
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      try {
        const dt = new DataTransfer();
        dt.items.add(files[0]);
        fileInput.files = dt.files;
      } catch (err) {
        console.warn("DataTransfer fallback:", err);
      }
      handleFileSelected(files[0]);
    }
  });

  // Handle standard input change
  fileInput.addEventListener("change", (e) => {
    if (fileInput.files.length > 0) {
      handleFileSelected(fileInput.files[0]);
    }
  });

  function handleFileSelected(file) {
    const validExtensions = ["log", "txt", "csv"];
    const ext = file.name.split(".").pop().toLowerCase();

    if (!validExtensions.includes(ext)) {
      alert("Invalid file format. Only .log, .txt, and .csv files are supported.");
      fileInput.value = "";
      filePreview.style.display = "none";
      submitBtn.disabled = true;
      return;
    }

    // 16MB limit check
    if (file.size > 16 * 1024 * 1024) {
      alert("File exceeds maximum upload limit of 16 MB.");
      fileInput.value = "";
      filePreview.style.display = "none";
      submitBtn.disabled = true;
      return;
    }

    fileNameEl.innerText = file.name;
    fileSizeEl.innerText = formatBytes(file.size);
    filePreview.style.display = "block";
    submitBtn.disabled = false;
  }

  function formatBytes(bytes) {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  }

  // Handle Form Submission with Progress Feedback
  if (uploadForm) {
    uploadForm.addEventListener("submit", function () {
      uploadProgress.style.display = "block";
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Analyzing & Ingesting Logs...';
      setTimeout(() => { submitBtn.disabled = true; }, 20);

      let progress = 20;
      const interval = setInterval(() => {
        if (progress < 90) {
          progress += 10;
          progressBar.style.width = progress + "%";
        } else {
          clearInterval(interval);
        }
      }, 250);
    });
  }
});
