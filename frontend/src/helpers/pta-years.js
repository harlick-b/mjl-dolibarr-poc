// Preserve a chosen year only when it exists in the destination Project.
export function choosePTAYear(
  years,
  selected,
  current = new Date().getFullYear(),
) {
  const sorted = [...years].map(Number).sort((a, b) => b - a)
  if (selected && sorted.includes(Number(selected))) return Number(selected)
  return sorted.find((year) => year <= current) ?? sorted.at(-1) ?? null
}
