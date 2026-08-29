"use client";

import { useState } from "react";

export interface ChartSeries {
  key: string;
  name: string;
  color: string;
  fillGradient?: boolean;
}

export interface TimeSeriesChartProps {
  title: string;
  description?: string;
  data: Array<Record<string, any>>;
  xAxisKey?: string;
  series: ChartSeries[];
  height?: number;
  valueFormatter?: (val: number) => string;
}

export default function TimeSeriesChart({
  title,
  description,
  data,
  xAxisKey = "date_label",
  series,
  height = 240,
  valueFormatter = (val) => val.toLocaleString(),
}: TimeSeriesChartProps) {
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);

  if (!data || data.length === 0) {
    return (
      <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
        <h4 className="text-sm font-semibold text-[var(--foreground)] mb-1">{title}</h4>
        <div className="h-48 flex items-center justify-center text-xs text-[var(--muted)]">
          No time-series points available for this range.
        </div>
      </div>
    );
  }

  // Calculate global min and max across all series
  let allVals: number[] = [];
  data.forEach((d) => {
    series.forEach((s) => {
      const v = Number(d[s.key] ?? 0);
      if (!isNaN(v)) allVals.push(v);
    });
  });

  const allZero = allVals.length === 0 || allVals.every((v) => v === 0);
  const rawMax = allVals.length > 0 ? Math.max(...allVals) : 0;
  // If all values are 0, use a clean baseline ceiling of 10 for neat grid steps without fractional noise
  const maxVal = allZero ? 10 : (rawMax > 0 ? rawMax : 10);
  const minVal = 0; // Baseline zero for revenue / counts

  // SVG dimensions
  const svgWidth = 600;
  const svgHeight = height;
  const paddingLeft = 40;
  const paddingRight = 20;
  const paddingTop = 20;
  const paddingBottom = 30;

  const chartW = svgWidth - paddingLeft - paddingRight;
  const chartH = svgHeight - paddingTop - paddingBottom;

  const getX = (idx: number) => {
    if (data.length <= 1) return paddingLeft + chartW / 2;
    return paddingLeft + (idx / (data.length - 1)) * chartW;
  };

  const getY = (val: number) => {
    const ratio = (val - minVal) / (maxVal - minVal || 1);
    return paddingTop + chartH - ratio * chartH;
  };

  // Generate SVG paths for each series
  const seriesPaths = series.map((s) => {
    const points = data.map((d, idx) => ({
      x: getX(idx),
      y: getY(Number(d[s.key] ?? 0)),
    }));

    if (points.length === 0) return { ...s, linePath: "", areaPath: "", points: [] };

    const linePath = points.reduce((acc, p, i) => `${acc} ${i === 0 ? "M" : "L"} ${p.x} ${p.y}`, "");

    const firstX = points[0].x;
    const lastX = points[points.length - 1].x;
    const baseY = paddingTop + chartH;
    const areaPath = `${linePath} L ${lastX} ${baseY} L ${firstX} ${baseY} Z`;

    return {
      ...s,
      linePath,
      areaPath,
      points,
    };
  });

  // Y-axis grid ticks (4 steps)
  const yTicks = [0, 0.33, 0.66, 1].map((ratio) => {
    const val = minVal + ratio * (maxVal - minVal);
    const y = paddingTop + chartH - ratio * chartH;
    return { val, y };
  });

  return (
    <div className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs flex flex-col justify-between">
      {/* Header & Legends */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <div>
          <h4 className="text-sm font-semibold text-[var(--foreground)] tracking-tight">
            {title}
          </h4>
          {description && (
            <p className="text-xs text-[var(--muted)] mt-0.5">{description}</p>
          )}
        </div>

        {/* Legend */}
        <div className="flex items-center gap-4 flex-wrap">
          {series.map((s) => (
            <div key={s.key} className="flex items-center gap-1.5 text-xs text-[var(--muted)]">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: s.color }} />
              <span className="font-medium text-[var(--foreground)]">{s.name}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Interactive SVG Chart Canvas */}
      <div className="relative w-full overflow-hidden">
        <svg
          viewBox={`0 0 ${svgWidth} ${svgHeight}`}
          className="w-full h-auto overflow-visible select-none"
          onMouseLeave={() => setHoverIndex(null)}
        >
          <defs>
            {series.map((s, idx) => (
              <linearGradient key={`grad-${s.key}`} id={`grad-${s.key}-${idx}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={s.color} stopOpacity="0.25" />
                <stop offset="100%" stopColor={s.color} stopOpacity="0.0" />
              </linearGradient>
            ))}
          </defs>

          {/* Horizontal Grid lines */}
          {yTicks.map((tick, i) => (
            <g key={i}>
              <line
                x1={paddingLeft}
                y1={tick.y}
                x2={svgWidth - paddingRight}
                y2={tick.y}
                stroke="var(--border-subtle)"
                strokeDasharray="4 4"
                strokeWidth="1"
              />
              <text
                x={paddingLeft - 8}
                y={tick.y + 3}
                textAnchor="end"
                className="text-[9px] fill-[var(--muted-soft)] font-mono"
              >
                {valueFormatter(tick.val)}
              </text>
            </g>
          ))}

          {/* Area Fills & Lines */}
          {seriesPaths.map((sp, idx) => (
            <g key={sp.key}>
              {sp.fillGradient !== false && (
                <path
                  d={sp.areaPath}
                  fill={`url(#grad-${sp.key}-${idx})`}
                  className="transition-all duration-300 pointer-events-none"
                />
              )}
              <path
                d={sp.linePath}
                fill="none"
                stroke={sp.color}
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="transition-all duration-300 pointer-events-none"
              />
            </g>
          ))}

          {/* Hover Guides & Interactive Rects */}
          {data.map((_, idx) => {
            const x = getX(idx);
            const isHovered = hoverIndex === idx;

            return (
              <g key={idx}>
                {/* Hit test area */}
                <rect
                  x={x - chartW / (data.length * 2 || 1)}
                  y={paddingTop}
                  width={chartW / (data.length || 1)}
                  height={chartH}
                  fill="transparent"
                  className="cursor-pointer"
                  onMouseEnter={() => setHoverIndex(idx)}
                />

                {isHovered && (
                  <>
                    <line
                      x1={x}
                      y1={paddingTop}
                      x2={x}
                      y2={paddingTop + chartH}
                      stroke="var(--primary)"
                      strokeWidth="1.5"
                      strokeDasharray="3 3"
                      className="pointer-events-none"
                    />
                    {seriesPaths.map((sp) => {
                      const pt = sp.points[idx];
                      if (!pt) return null;
                      return (
                        <circle
                          key={sp.key}
                          cx={pt.x}
                          cy={pt.y}
                          r="4.5"
                          fill="var(--surface-elevated)"
                          stroke={sp.color}
                          strokeWidth="2.5"
                          className="pointer-events-none shadow-md"
                        />
                      );
                    })}
                  </>
                )}
              </g>
            );
          })}

          {/* X Axis Labels */}
          {data.map((d, idx) => {
            // Show every Nth label if many points
            const step = data.length > 15 ? Math.ceil(data.length / 7) : (data.length > 8 ? 2 : 1);
            if (idx % step !== 0 && idx !== data.length - 1) return null;

            const x = getX(idx);
            return (
              <text
                key={idx}
                x={x}
                y={svgHeight - 8}
                textAnchor="middle"
                className="text-[10px] fill-[var(--muted)] font-medium"
              >
                {d[xAxisKey]}
              </text>
            );
          })}
        </svg>

        {/* Floating Tooltip Box */}
        {hoverIndex !== null && data[hoverIndex] && (
          <div
            className="absolute top-2 z-10 px-3 py-2 rounded-lg bg-[var(--surface)] border border-[var(--border)] shadow-lg pointer-events-none text-xs flex flex-col gap-1 transition-all"
            style={{
              left: `${Math.min(80, Math.max(10, (hoverIndex / (data.length - 1 || 1)) * 100))}%`,
              transform: "translateX(-50%)",
            }}
          >
            <div className="font-semibold text-[var(--foreground)] border-b border-[var(--border-subtle)] pb-1 mb-1">
              {data[hoverIndex][xAxisKey]}
            </div>
            {series.map((s) => (
              <div key={s.key} className="flex items-center justify-between gap-3 text-[11px]">
                <div className="flex items-center gap-1.5 text-[var(--muted)]">
                  <span className="w-2 h-2 rounded-full" style={{ backgroundColor: s.color }} />
                  <span>{s.name}:</span>
                </div>
                <span className="font-semibold font-mono text-[var(--foreground)]">
                  {valueFormatter(Number(data[hoverIndex][s.key] ?? 0))}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
