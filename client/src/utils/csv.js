// CSV helpers (RFC 4180 quoting + spreadsheet formula-injection guard).

// UTF-8 byte order mark. Excel assumes a legacy code page without it and
// garbles non-ASCII text (e.g. Japanese).
const BOM = "﻿";

// Characters that make Excel/Sheets/LibreOffice treat a cell as a formula.
const FORMULA_TRIGGER = /^[=+\-@\t\r]/;

// Convert one cell value to its CSV text form.
export function escapeCsvField(value) {
  if (value === null || value === undefined) return "";

  // Numbers are emitted verbatim so negatives stay numeric (no ' prefix).
  if (typeof value === "number")
    return Number.isFinite(value) ? String(value) : "";

  let text = String(value);

  // Formula-injection guard: a leading ' makes spreadsheets treat the cell as
  // text. Applied to strings only, before quoting.
  if (FORMULA_TRIGGER.test(text)) text = `'${text}`;

  // RFC 4180: quote fields containing comma, quote, CR or LF; double any
  // embedded quotes.
  if (/[",\r\n]/.test(text)) text = `"${text.replace(/"/g, '""')}"`;

  return text;
}

// columns: [{ header: string, value: (row) => string | number }]
// Returns a CSV string with BOM, CRLF line endings (per RFC 4180).
// Optional `decimals` on a column renders numeric values with fixed decimals
// (plain "1234.50": no symbol, no thousands separator).
export function toCsv(columns, rows) {
  const lines = [columns.map((c) => escapeCsvField(c.header)).join(",")];
  for (const row of rows) {
    lines.push(
      columns
        .map((c) => {
          const v = c.value(row);
          // Optional per-column formatter for numbers (fixed decimals).
          return typeof v === "number" && c.decimals !== undefined
            ? v.toFixed(c.decimals)
            : escapeCsvField(v);
        })
        .join(","),
    );
  }
  return BOM + lines.join("\r\n") + "\r\n";
}

// Trigger a browser download via Blob + temporary anchor.
export function downloadCsv(filename, csvString) {
  const blob = new Blob([csvString], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.style.display = "none";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  // Release the blob; deferred so the download has started.
  setTimeout(() => URL.revokeObjectURL(url), 0);
}
