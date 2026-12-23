const fileInput = document.querySelector('#file-input');
const dropzone = document.querySelector('#dropzone');
const extractButton = document.querySelector('#extract-button');
const outputText = document.querySelector('#output-text');
const acceptedTypes = [
  'application/pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'image/png',
  'image/jpeg',
  'image/webp',
];
const maxFileSize = 15 * 1024 * 1024;
// Set window.ATS_API_URL before app.js to use a different backend URL.
const atsApiUrl = window.ATS_API_URL || '/api/analyze';
const apiBaseUrl = atsApiUrl.replace(/\/analyze\/?$/, '');
let selectedFile = null;
let workerPromise = null;
let toastTimer;
let isExtracting = false;
let lastAnalyzedCandidate = null;
let savedCandidateId = null;

if (window.pdfjsLib) pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';

document.querySelector('#browse-button').addEventListener('click', (event) => { event.stopPropagation(); fileInput.click(); });
dropzone.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('keydown', (event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); fileInput.click(); } });
fileInput.addEventListener('change', () => { if (fileInput.files[0]) selectFile(fileInput.files[0]); });
for (const eventName of ['dragenter', 'dragover']) dropzone.addEventListener(eventName, (event) => { event.preventDefault(); dropzone.classList.add('dragging'); });
for (const eventName of ['dragleave', 'drop']) dropzone.addEventListener(eventName, (event) => { event.preventDefault(); dropzone.classList.remove('dragging'); });
dropzone.addEventListener('drop', (event) => { const file = event.dataTransfer.files[0]; if (file) selectFile(file); });
document.querySelector('#remove-file').addEventListener('click', clearFile);
extractButton.addEventListener('click', extractText);
document.querySelector('#copy-button').addEventListener('click', copyText);
document.querySelector('#download-button').addEventListener('click', downloadText);
document.querySelector('#send-button').addEventListener('click', sendToAts);
document.querySelector('#save-button').addEventListener('click', saveCandidate);
document.querySelector('.help-button').addEventListener('click', () => showToast('Images & scanned PDFs use browser OCR. DOCX & text PDFs use /api/extract; analysis sends text to /api/analyze.'));
outputText.addEventListener('input', () => {
  updateWordCount();
  lastAnalyzedCandidate = null;
  savedCandidateId = null;
  document.querySelector('#save-button').classList.add('hidden');
});

function selectFile(file) {
  if (isExtracting) return showToast('Please wait for the current extraction to finish.');
  const error = document.querySelector('#error-message');
  error.classList.add('hidden');
  if (!acceptedTypes.includes(file.type) && !/\.(pdf|docx|png|jpe?g|webp)$/i.test(file.name)) return showError('Choose a PDF, DOCX, PNG, JPG, or WEBP file.');
  if (file.size > maxFileSize) return showError('This file is larger than 15 MB. Choose a smaller file.');
  selectedFile = file;
  document.querySelector('#file-name').textContent = file.name;
  document.querySelector('#file-size').textContent = formatBytes(file.size);
  const typeIcon = document.querySelector('.file-type-icon');
  typeIcon.textContent = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf') ? 'PDF' : file.name.split('.').pop().toUpperCase().slice(0, 4);
  document.querySelector('#file-card').classList.remove('hidden');
  dropzone.classList.add('has-file');
  extractButton.disabled = false;
  extractButton.querySelector('.button-label').textContent = 'Extract text';
  outputText.classList.add('hidden');
  document.querySelector('#empty-result').classList.remove('hidden');
  document.querySelector('#result-footer').classList.add('hidden');
  document.querySelector('#analysis-area').classList.add('hidden');
  document.querySelector('#result-state').className = 'result-state';
  document.querySelector('#result-state').innerHTML = '<span></span> Waiting';
}

function clearFile() {
  if (isExtracting) return;
  selectedFile = null;
  fileInput.value = '';
  lastAnalyzedCandidate = null;
  savedCandidateId = null;
  outputText.value = '';
  updateWordCount();
  document.querySelector('#file-card').classList.add('hidden');
  document.querySelector('#error-message').classList.add('hidden');
  outputText.classList.add('hidden');
  document.querySelector('#result-footer').classList.add('hidden');
  document.querySelector('#save-button').classList.add('hidden');
  document.querySelector('#analysis-area').classList.add('hidden');
  document.querySelector('#empty-result').classList.remove('hidden');
  document.querySelector('#result-state').className = 'result-state';
  document.querySelector('#result-state').innerHTML = '<span></span> Waiting';
  extractButton.disabled = true;
  dropzone.classList.remove('has-file');
}

async function extractViaBackend(file) {
  const formData = new FormData();
  formData.append('file', file);
  const response = await fetch(`${apiBaseUrl}/extract`, { method: 'POST', body: formData });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const err = new Error(payload.error || `Backend returned HTTP ${response.status}.`);
    err.code = payload.code;
    throw err;
  }
  return payload.resumeText || '';
}

async function extractText() {
  if (!selectedFile || isExtracting) return;
  setBusy(true);
  lastAnalyzedCandidate = null;
  savedCandidateId = null;
  document.querySelector('#save-button').classList.add('hidden');
  document.querySelector('#empty-result').classList.add('hidden');
  document.querySelector('#progress-area').classList.remove('hidden');
  document.querySelector('#result-footer').classList.add('hidden');
  outputText.classList.add('hidden');
  document.querySelector('#result-state').className = 'result-state';
  document.querySelector('#result-state').innerHTML = '<span></span> Working';
  setProgress(2, 'Preparing your file…', 'Checking document format.');
  try {
    const lowerName = selectedFile.name.toLowerCase();
    const isDocx = selectedFile.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' || lowerName.endsWith('.docx');
    const isPdf = selectedFile.type === 'application/pdf' || lowerName.endsWith('.pdf');
    let text = '';

    if (isDocx) {
      setProgress(35, 'Extracting DOCX text…', 'Sending document to backend extractor.');
      text = await extractViaBackend(selectedFile);
    } else if (isPdf) {
      setProgress(20, 'Checking PDF text…', 'Trying fast backend text extraction.');
      try {
        text = await extractViaBackend(selectedFile);
      } catch (err) {
        if (err.code && err.code !== 'NO_EXTRACTABLE_TEXT') throw err;
        // Scanned PDF or backend unavailable: fall back to browser-side PDF.js + Tesseract.js OCR.
      }
    }

    if (!text) {
      if (!window.Tesseract) throw new Error('The OCR engine could not load. Check your internet connection and try again.');
      const worker = await getWorker();
      const pages = await getPageImages(selectedFile);
      const results = [];
      for (let index = 0; index < pages.length; index++) {
        setProgress(5 + Math.round(index / pages.length * 90), pages.length > 1 ? `Reading page ${index + 1} of ${pages.length}…` : 'Reading your resume…', 'OCR is recognizing text in your document.');
        const result = await worker.recognize(pages[index], {}, { text: true });
        if (result.data.text.trim()) results.push(result.data.text.trim());
      }
      text = results.join('\n\n');
    }

    if (!text) throw new Error('No text was found. Try a clearer image or a higher quality scan.');
    outputText.value = text;
    updateWordCount();
    setProgress(100, 'Text extraction complete', 'Review the text below. You can edit it before copying or downloading.');
    document.querySelector('#progress-area').classList.add('hidden');
    outputText.classList.remove('hidden');
    document.querySelector('#result-footer').classList.remove('hidden');
    document.querySelector('#analysis-area').classList.add('hidden');
    document.querySelector('#result-state').className = 'result-state ready';
    document.querySelector('#result-state').innerHTML = '<span></span> Complete';
  } catch (error) {
    document.querySelector('#progress-area').classList.add('hidden');
    document.querySelector('#empty-result').classList.remove('hidden');
    showError(error.message || 'Something went wrong while reading this file.');
    document.querySelector('#result-state').innerHTML = '<span></span> Waiting';
  } finally {
    setBusy(false);
  }
}

async function getWorker() {
  if (!workerPromise) workerPromise = Tesseract.createWorker('eng', 1, { logger: (message) => {
    if (message.status === 'recognizing text') setProgress(8 + Math.round(message.progress * 82), 'Recognizing text…', 'This can take a little while for scanned documents.');
  } });
  try { return await workerPromise; } catch (error) { workerPromise = null; throw error; }
}

async function getPageImages(file) {
  if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) return [file];
  if (!window.pdfjsLib) throw new Error('The PDF reader could not load. Check your internet connection and try again.');
  const pdf = await pdfjsLib.getDocument({ data: await file.arrayBuffer() }).promise;
  if (pdf.numPages > 10) throw new Error('This demo supports up to 10 PDF pages at a time.');
  const images = [];
  for (let pageNumber = 1; pageNumber <= pdf.numPages; pageNumber++) {
    const page = await pdf.getPage(pageNumber);
    const viewport = page.getViewport({ scale: Math.min(2, 1800 / page.getViewport({ scale: 1 }).width) });
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(viewport.width);
    canvas.height = Math.round(viewport.height);
    await page.render({ canvasContext: canvas.getContext('2d'), viewport }).promise;
    images.push(canvas);
  }
  return images;
}

function setProgress(percent, label, detail) {
  document.querySelector('#progress-fill').style.width = `${Math.min(100, percent)}%`;
  document.querySelector('#progress-percent').textContent = `${Math.min(100, percent)}%`;
  document.querySelector('#progress-label').textContent = label;
  document.querySelector('#progress-detail').textContent = detail;
}
function setBusy(busy) { isExtracting = busy; extractButton.disabled = busy || !selectedFile; extractButton.querySelector('.button-label').textContent = busy ? 'Extracting…' : 'Extract text'; }
async function sendToAts() {
  const sendButton = document.querySelector('#send-button');
  const area = document.querySelector('#analysis-area');
  const status = document.querySelector('#analysis-status');
  const indicator = document.querySelector('#analysis-indicator');
  const result = document.querySelector('#analysis-output');
  const resumeText = outputText.value.trim();
  if (!resumeText) return;

  sendButton.disabled = true;
  sendButton.querySelector('.button-arrow').textContent = '…';
  area.classList.remove('hidden', 'failed');
  status.textContent = 'Sending resume text to ATS…';
  indicator.textContent = '';
  result.textContent = '';
  try {
    const response = await fetch(atsApiUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json, text/plain' },
      body: JSON.stringify({ resumeText })
    });
    const responseText = await response.text();
    let payload = responseText;
    try { payload = responseText ? JSON.parse(responseText) : ''; } catch { /* display plain-text responses as-is */ }
    if (!response.ok) {
      const reason = typeof payload === 'object' && payload ? payload.error || payload.message : payload;
      throw new Error(reason || `Backend returned HTTP ${response.status}.`);
    }
    status.textContent = 'ATS response';
    indicator.textContent = 'Received';
    result.textContent = typeof payload === 'string' ? payload : JSON.stringify(payload, null, 2);
    if (payload && typeof payload === 'object' && payload.candidate_id) {
      lastAnalyzedCandidate = payload;
      savedCandidateId = null;
      const saveBtn = document.querySelector('#save-button');
      saveBtn.disabled = false;
      saveBtn.textContent = 'Save candidate';
      saveBtn.classList.remove('hidden');
    }
  } catch (error) {
    area.classList.add('failed');
    status.textContent = 'Could not reach the ATS backend';
    indicator.textContent = '';
    result.textContent = `${error.message || 'Request failed.'}\n\nExpected endpoint: POST ${atsApiUrl}\nRequest JSON: { "resumeText": "…" }`;
  } finally {
    sendButton.disabled = false;
    sendButton.querySelector('.button-arrow').textContent = '→';
  }
}

async function saveCandidate() {
  if (!lastAnalyzedCandidate || savedCandidateId) return;
  const saveBtn = document.querySelector('#save-button');
  saveBtn.disabled = true;
  saveBtn.textContent = 'Saving…';
  try {
    const response = await fetch(`${apiBaseUrl}/candidates`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify(lastAnalyzedCandidate),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(payload.error || `Backend returned HTTP ${response.status}.`);
    }
    savedCandidateId = payload.candidate_id;
    saveBtn.textContent = `Saved (${savedCandidateId})`;
    showToast('Candidate saved to database');
  } catch (error) {
    saveBtn.disabled = false;
    saveBtn.textContent = 'Save candidate';
    showToast(error.message || 'Could not save candidate.');
  }
}
function showError(message) { const error = document.querySelector('#error-message'); error.textContent = message; error.classList.remove('hidden'); }
function updateWordCount() { const count = outputText.value.trim() ? outputText.value.trim().split(/\s+/).length : 0; document.querySelector('#word-count').textContent = `${count} ${count === 1 ? 'word' : 'words'}`; }
function formatBytes(bytes) { return bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`; }
async function copyText() { try { await navigator.clipboard.writeText(outputText.value); showToast('Text copied to clipboard'); } catch { outputText.select(); document.execCommand('copy'); showToast('Text copied to clipboard'); } }
function downloadText() { const blob = new Blob([outputText.value], { type: 'text/plain;charset=utf-8' }); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = `${(selectedFile?.name || 'resume').replace(/\.[^.]+$/, '')}-text.txt`; link.click(); URL.revokeObjectURL(url); }
function showToast(message) { const toast = document.querySelector('#toast'); toast.textContent = message; toast.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => toast.classList.remove('show'), 2600); }
