export const display = (v, unit = "") =>
  v == null
    ? "Unavailable"
    : typeof v === "boolean"
      ? v
        ? "Yes"
        : "No"
      : v + unit;
export const duration = (s) =>
  s == null
    ? "Unavailable"
    : Math.floor(s / 3600) + "h " + Math.floor((s % 3600) / 60) + "m";
