import type { HistoryRow } from "../api";

type HistoryMarketBoardProps = {
  rows: HistoryRow[];
};

function formatNumber(value: number | null | undefined, digits = 2) {
  if (value == null || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

function toDisplayDirection(direction: string) {
  if (direction.includes("up")) return "USD Up";
  if (direction.includes("down")) return "USD Down";
  return "Flat";
}

function getDirectionTone(direction: string) {
  if (direction.includes("up")) {
    return "border-rose-300/25 bg-rose-400/10 text-rose-100";
  }
  if (direction.includes("down")) {
    return "border-emerald-300/25 bg-emerald-400/10 text-emerald-100";
  }
  return "border-white/15 bg-white/8 text-white/72";
}

function getStreak(rows: HistoryRow[]) {
  if (rows.length === 0) return 0;
  const latestDirection = rows[rows.length - 1].direction;
  let streak = 0;

  for (let index = rows.length - 1; index >= 0; index -= 1) {
    if (rows[index].direction !== latestDirection) break;
    streak += 1;
  }

  return streak;
}

export function HistoryMarketBoard({ rows }: HistoryMarketBoardProps) {
  if (rows.length === 0) {
    return null;
  }

  const latest = rows[rows.length - 1];
  const first = rows[0];
  const recentRows = rows.slice(-5).reverse();
  const rates = rows.map((row) => row.rate);
  const changes = rows.map((row) => row.change ?? 0);
  const positiveDays = rows.filter((row) => (row.change ?? 0) > 0).length;
  const negativeDays = rows.filter((row) => (row.change ?? 0) < 0).length;
  const averageChange = changes.reduce((sum, value) => sum + value, 0) / Math.max(changes.length, 1);
  const maxRate = Math.max(...rates);
  const minRate = Math.min(...rates);
  const selectedMove = latest.rate - first.rate;
  const realizedVolatility = Math.sqrt(
    changes.reduce((sum, value) => sum + value ** 2, 0) / Math.max(changes.length, 1),
  );
  const streak = getStreak(rows);
  const factorTags = latest.factor_tags
    .split(/[;|,]/)
    .map((tag) => tag.trim())
    .filter(Boolean)
    .slice(0, 6);

  const boardCards = [
    {
      label: "Selected Move",
      value: formatNumber(selectedMove),
      hint: `${toDisplayDirection(latest.direction)} trend`,
    },
    {
      label: "Range High / Low",
      value: `${formatNumber(maxRate)} / ${formatNumber(minRate)}`,
      hint: `${rows.length} sessions`,
    },
    {
      label: "Avg Daily Move",
      value: formatNumber(averageChange),
      hint: `RMS volatility ${formatNumber(realizedVolatility)}`,
    },
    {
      label: "Market Breadth",
      value: `${positiveDays} / ${negativeDays}`,
      hint: `${streak}-day current streak`,
    },
  ];

  return (
    <div className="space-y-4">
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {boardCards.map((card) => (
          <div
            key={card.label}
            className="rounded-[24px] border border-white/10 bg-gradient-to-br from-white/10 via-white/[0.05] to-transparent px-4 py-4"
          >
            <p className="font-display text-[10px] uppercase tracking-[0.26em] text-white/42">
              {card.label}
            </p>
            <p className="mt-3 font-display text-lg text-white">{card.value}</p>
            <p className="mt-2 text-xs text-white/55">{card.hint}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,0.8fr)]">
        <div className="rounded-[28px] border border-white/10 bg-slate-950/28 p-5">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="font-display text-sm uppercase tracking-[0.25em] text-white/55">
                Signal Tape
              </p>
              <p className="mt-2 text-sm text-white/54">
                Latest loaded factor tags for the selected market window.
              </p>
            </div>
            <span
              className={`rounded-full border px-3 py-1.5 text-[11px] uppercase tracking-[0.2em] ${getDirectionTone(
                latest.direction,
              )}`}
            >
              {toDisplayDirection(latest.direction)}
            </span>
          </div>

          <div className="mt-5 flex flex-wrap gap-3">
            {factorTags.map((tag) => (
              <span
                key={tag}
                className="rounded-full border border-cyan-300/14 bg-cyan-300/8 px-4 py-2 text-xs uppercase tracking-[0.16em] text-cyan-50/78"
              >
                {tag.split("_").join(" ")}
              </span>
            ))}
            {factorTags.length === 0 ? (
              <span className="text-sm text-white/45">No factor tags in the selected range.</span>
            ) : null}
          </div>
        </div>

        <div className="rounded-[28px] border border-white/10 bg-slate-950/28 p-5">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="font-display text-sm uppercase tracking-[0.25em] text-white/55">
                Recent Sessions
              </p>
              <p className="mt-2 text-sm text-white/54">Latest trading tape from the selected window.</p>
            </div>
          </div>

          <div className="mt-4 space-y-3">
            {recentRows.map((row) => (
              <div
                key={row.date}
                className="grid grid-cols-[82px_minmax(0,1fr)_110px] items-center gap-3 rounded-2xl border border-white/8 bg-white/4 px-4 py-3"
              >
                <div className="font-display text-sm text-white/74">{row.date.slice(5)}</div>
                <div className="min-w-0">
                  <p className="truncate text-sm text-white">{formatNumber(row.rate)}</p>
                  <p className="text-xs uppercase tracking-[0.16em] text-white/42">
                    {toDisplayDirection(row.direction)}
                  </p>
                </div>
                <div className="text-right">
                  <p
                    className={`font-display text-sm ${
                      (row.change ?? 0) > 0
                        ? "text-rose-200"
                        : (row.change ?? 0) < 0
                          ? "text-emerald-200"
                          : "text-white/66"
                    }`}
                  >
                    {formatNumber(row.change)}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
