// Folio | 2025 US Form 6765, Section B, lines 20–24 ONLY. See ../RULES.md.
// Inputs are reviewed QRE amounts, not raw expense totals. No eligibility logic.
(function (root) {
  'use strict';
  const years = [2022, 2023, 2024, 2025];
  function read(raw) {
    if (raw == null || (typeof raw === 'string' && raw.trim() === '')) return null;
    if (typeof raw !== 'string' && typeof raw !== 'number') return false;
    const s = String(raw).trim();
    // Never coerce whitespace, bad grouping, negatives or scientific notation to zero.
    const m = /^\$?(\d{1,9}|\d{1,3}(?:,\d{3}){1,2})(?:\.(\d{1,2}))?$/.exec(s);
    if (!m) return false;
    return 100n * BigInt(m[1].replace(/,/g, '')) + BigInt((m[2] || '').padEnd(2, '0'));
  }
  // Ratios of nonnegative integer cents. Half up, for display only.
  const dollars = (n, d = 1n) => Number((n + d / 2n) / d) / 100;
  function calculate(input) {
    const out = {status:'missing', missing:[], invalid:[], rate:null,
      line20:null, line21:null, line22:null, line23:null, line24:null};
    const cents = years.map(y => {
      const amount = read(input && Object.prototype.hasOwnProperty.call(input,y) ? input[y] : null);
      if (amount === null) out.missing.push(y);
      if (amount === false) out.invalid.push(y);
      return amount;
    });
    const [a,b,c,current] = cents;
    if (typeof current === 'bigint') out.line20 = dollars(current);
    if (cents.slice(0,3).every(x => typeof x === 'bigint')) out.line21 = dollars(a+b+c);
    if (out.invalid.length) out.status = 'invalid';
    if (out.invalid.length || out.missing.length) return out;
    out.status = 'ready';
    // IRC §41(c)(4)(B) is triggered by an actual zero, not missing information.
    if (a === 0n || b === 0n || c === 0n) {
      out.rate = 0.06;
      out.line24 = dollars(current * 6n, 100n);
    } else {
      const prior = a+b+c;
      const excessTimesSix = current * 6n > prior ? current * 6n - prior : 0n;
      out.rate = 0.14;
      out.line22 = dollars(prior, 6n);
      out.line23 = dollars(excessTimesSix, 6n);
      out.line24 = dollars(excessTimesSix * 14n, 600n);
    }
    return out;
  }
  // Caller supplies confirmed amounts only. Never clears a missing worksheet.
  function preview(input) {
    const result = calculate(input);
    if (result.status === 'ready') return result.line24;
    if (result.invalid.length || result.line20 === null) return null;
    const priorZero = years.slice(0,3).some(y => !result.missing.includes(y) && read(input[y]) === 0n);
    return priorZero ? dollars(read(result.line20) * 6n, 100n) : null;
  }
  const api = Object.freeze({calculate,preview});
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.FolioTax = api;
})(globalThis);
