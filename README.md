# Parse — Resume text extractor

A small, client-side resume OCR demo. Upload a scanned image or PDF and the app extracts editable text in the browser using Tesseract.js. PDF pages are rasterized with PDF.js before OCR. When the user clicks **Send to ATS**, the editable text is sent to the ATS backend.

## Run it

Open `index.html` in a modern browser, or serve the folder with any static web server (for example, `python -m http.server 8000`) and visit `http://localhost:8000`.

The OCR and PDF libraries load from CDNs, so an internet connection is needed. The first OCR run downloads the English language model and may take a little longer. The demo accepts PDF, PNG, JPG, TIFF, and WEBP files up to 15 MB; PDFs are limited to 10 pages.

## ATS backend handoff

The frontend sends the text to `POST /api/analyze` as JSON:

```json
{ "resumeText": "...extracted or edited resume text..." }
```

The response can be JSON or plain text; the UI displays it. Configure a different endpoint by setting `window.ATS_API_URL` before `app.js` loads. If the frontend and backend use different origins, the backend must allow the frontend origin with CORS. The backend teammate can implement this route and connect it to the LLM; this project only sends the text and displays the response.
