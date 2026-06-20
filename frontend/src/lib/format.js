export const formatTime = (iso) => {
  if (!iso) return "—";
  try {
    const d = new Date(iso);
    return d.toLocaleString("en-US", {
      year: "numeric",
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    });
  } catch {
    return iso;
  }
};

export const formatMs = (n) => {
  if (n == null) return "—";
  return `${Math.round(n)}ms`;
};

export const formatNum = (n) => {
  if (n == null) return "—";
  return new Intl.NumberFormat("en-US").format(n);
};
