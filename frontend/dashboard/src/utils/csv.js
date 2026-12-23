// CSV generation and download helpers used by the Reports page.
// Downloads are real files produced in the browser (Blob + anchor click).

function escapeCell(value) {
  if (value === null || value === undefined) return '';
  const text = String(value);
  if (/[",\n\r]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

export function toCsv(headers, rows) {
  const head = headers.map(escapeCell).join(',');
  const body = rows.map((row) => headers.map((header) => escapeCell(row[header])).join(','));
  return [head, ...body].join('\r\n');
}

export function downloadCsv(filename, headers, rows) {
  try {
    const csv = toCsv(headers, rows);
    const blob = new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename.endsWith('.csv') ? filename : `${filename}.csv`;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    setTimeout(() => URL.revokeObjectURL(url), 500);
    return rows.length;
  } catch (error) {
    console.error('CSV export failed', error);
    throw error;
  }
}

export function timestampSlug() {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}-${pad(now.getHours())}${pad(now.getMinutes())}`;
}
