// Formatting shared by the Python cost charts and the loop widget.

/** A duration in nanoseconds as a short human string: "35 µs", "1.2 s", "3 min". */
export function formatNs(ns: number): string {
  if (ns >= 60e9) {
    const min = ns / 60e9;
    return min >= 120 ? `${Math.round(min / 60)} h` : `${min >= 10 ? Math.round(min) : min.toFixed(1)} min`;
  }
  const units: [number, string][] = [
    [1e9, 's'],
    [1e6, 'ms'],
    [1e3, 'µs'],
    [1, 'ns'],
  ];
  for (const [scale, name] of units) {
    if (ns >= scale) {
      const v = ns / scale;
      return `${v >= 10 ? Math.round(v) : v.toFixed(1)} ${name}`;
    }
  }
  return `${ns.toFixed(2)} ns`;
}

/** 1000 → "1k", 1000000 → "1M". */
export function formatN(n: number): string {
  return n >= 1e6 ? `${n / 1e6}M` : n >= 1e3 ? `${n / 1e3}k` : String(n);
}
