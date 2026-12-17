import type { ServiceDefinition } from "@/lib/services-catalog";

type DiagramVariant = ServiceDefinition["diagramVariant"];

interface ArchitecturalDiagramProps {
  variant: DiagramVariant;
  code: string;
  label?: string;
  theme?: "dark" | "light";
  className?: string;
}

export function ArchitecturalDiagram({
  variant,
  code,
  label = "ARCHITECTURAL STUDY · AWAITING APPROVED PHOTOGRAPHY",
  theme = "dark",
  className = "",
}: ArchitecturalDiagramProps) {
  const isDark = theme === "dark";
  const bgClass = isDark
    ? "bg-[#10100F] border-white/15 text-[#EFEEE9]"
    : "bg-[#E7E5DD] border-[#090909]/15 text-[#090909]";
  const strokePrimary = isDark ? "#EFEEE9" : "#090909";
  const strokeMuted = isDark ? "rgba(239,238,233,0.22)" : "rgba(9,9,9,0.2)";
  const accent = isDark ? "#D4AF37" : "#705717";

  return (
    <figure
      className={`relative overflow-hidden border ${bgClass} ${className}`}
    >
      <div
        className={`pointer-events-none absolute inset-0 ${
          isDark ? "pub-grid-dark" : "pub-grid-light"
        }`}
        aria-hidden="true"
      />

      <div className="relative flex items-center justify-between border-b border-current/10 px-4 py-2.5">
        <span className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
          {isDark ? (
            <span className="text-[#D4AF37]">{code}</span>
          ) : (
            <span className="text-[#705717]">{code}</span>
          )}
        </span>
        <span className="pub-mono text-[9px] uppercase tracking-[0.16em] opacity-65">
          SCALE 1:20 · KOLKATA STUDIO
        </span>
      </div>

      <div className="relative aspect-[16/10] w-full p-5 sm:p-7">
        <svg
          viewBox="0 0 640 400"
          className="h-full w-full"
          role="img"
          aria-label={`${code} technical architectural composition`}
        >
          {/* Outer drafting registration marks */}
          <path
            d="M24 44 L24 24 L44 24 M596 24 L616 24 L616 44 M24 356 L24 376 L44 376 M596 376 L616 376 L616 356"
            fill="none"
            stroke={accent}
            strokeWidth="1.5"
          />

          {variant === "led-fascia" && (
            <g>
              <rect
                x="72"
                y="92"
                width="496"
                height="180"
                fill="none"
                stroke={strokePrimary}
                strokeWidth="2"
              />
              <rect
                x="88"
                y="108"
                width="464"
                height="148"
                fill="none"
                stroke={strokeMuted}
                strokeDasharray="6 6"
              />
              {/* 3D illuminated letterforms elevation */}
              <path
                d="M150 212 L182 142 L214 212 M162 190 L202 190"
                fill="none"
                stroke={accent}
                strokeWidth="6"
              />
              <path
                d="M250 142 L250 212 M250 142 L286 142 C308 142 318 156 318 177 C318 198 308 212 286 212 L250 212"
                fill="none"
                stroke={strokePrimary}
                strokeWidth="5"
              />
              <path
                d="M412 154 C402 145 388 140 374 142 C352 145 340 160 340 177 C340 197 354 212 376 212 C394 212 408 202 412 186 L380 186"
                fill="none"
                stroke={accent}
                strokeWidth="5"
              />
              <line x1="72" y1="306" x2="568" y2="306" stroke={strokeMuted} />
              <line x1="72" y1="300" x2="72" y2="312" stroke={accent} />
              <line x1="568" y1="300" x2="568" y2="312" stroke={accent} />
              <text
                x="320"
                y="328"
                textAnchor="middle"
                fill={strokePrimary}
                fontSize="11"
                fontFamily="monospace"
                letterSpacing="3"
              >
                ACP CASSETTE SUB-FRAME + IP67 LED CHANNEL SECTION
              </text>
            </g>
          )}

          {variant === "3d-letter" && (
            <g>
              {/* Isometric 3D channel depth diagram */}
              <polygon
                points="140,260 220,100 265,100 345,260 302,260 285,222 200,222 183,260"
                fill="none"
                stroke={strokePrimary}
                strokeWidth="2.5"
              />
              <polygon
                points="162,246 236,88 281,88 361,246"
                fill="none"
                stroke={accent}
                strokeWidth="1.5"
                strokeDasharray="4 4"
              />
              <line x1="140" y1="260" x2="162" y2="246" stroke={accent} />
              <line x1="220" y1="100" x2="236" y2="88" stroke={accent} />
              <line x1="265" y1="100" x2="281" y2="88" stroke={accent} />
              <line x1="345" y1="260" x2="361" y2="246" stroke={accent} />
              {/* Cross-section callout */}
              <rect
                x="410"
                y="112"
                width="140"
                height="136"
                fill="none"
                stroke={strokeMuted}
              />
              <rect
                x="432"
                y="138"
                width="18"
                height="84"
                fill="none"
                stroke={accent}
                strokeWidth="2"
              />
              <line x1="450" y1="152" x2="520" y2="152" stroke={strokePrimary} />
              <line x1="450" y1="208" x2="520" y2="208" stroke={strokePrimary} />
              <circle cx="468" cy="180" r="6" fill={accent} />
              <text
                x="480"
                y="272"
                textAnchor="middle"
                fill={strokePrimary}
                fontSize="10"
                fontFamily="monospace"
                letterSpacing="2"
              >
                SS 304 RETURN + STANDOFF
              </text>
            </g>
          )}

          {variant === "acp-cladding" && (
            <g>
              {/* Cassette grid elevation */}
              {[0, 1, 2, 3].map((col) =>
                [0, 1].map((row) => (
                  <rect
                    key={`${col}-${row}`}
                    x={86 + col * 118}
                    y={86 + row * 98}
                    width="108"
                    height="88"
                    fill="none"
                    stroke={col === 1 && row === 0 ? accent : strokePrimary}
                    strokeWidth={col === 1 && row === 0 ? "2" : "1.5"}
                  />
                )),
              )}
              <line x1="86" y1="304" x2="554" y2="304" stroke={strokeMuted} />
              <text
                x="320"
                y="328"
                textAnchor="middle"
                fill={strokePrimary}
                fontSize="11"
                fontFamily="monospace"
                letterSpacing="2.5"
              >
                4MM PVDF TRAY CASSETTE + 10MM SILICONE SHADOW JOINT
              </text>
            </g>
          )}

          {variant === "cnc-jali" && (
            <g>
              <rect
                x="110"
                y="64"
                width="420"
                height="244"
                fill="none"
                stroke={strokePrimary}
                strokeWidth="2"
              />
              {[0, 1, 2, 3, 4].map((c) =>
                [0, 1, 2].map((r) => {
                  const cx = 152 + c * 84;
                  const cy = 108 + r * 78;
                  return (
                    <g key={`${c}-${r}`}>
                      <polygon
                        points={`${cx},${cy - 26} ${cx + 26},${cy} ${cx},${cy + 26} ${cx - 26},${cy}`}
                        fill="none"
                        stroke={accent}
                        strokeWidth="1.5"
                      />
                      <circle
                        cx={cx}
                        cy={cy}
                        r="8"
                        fill="none"
                        stroke={strokePrimary}
                        strokeWidth="1.2"
                      />
                    </g>
                  );
                }),
              )}
              <text
                x="320"
                y="334"
                textAnchor="middle"
                fill={strokePrimary}
                fontSize="11"
                fontFamily="monospace"
                letterSpacing="2.5"
              >
                CNC TOOLPATH LATTICE · BRIDGE INTEGRITY VERIFIED
              </text>
            </g>
          )}

          {(variant === "commercial-interior" ||
            variant === "hospitality-space" ||
            variant === "office-system" ||
            variant === "retail-system" ||
            variant === "metal-frame" ||
            variant === "custom-furniture") && (
            <g>
              {/* Orthographic spatial & structural elevation */}
              <rect
                x="84"
                y="76"
                width="472"
                height="220"
                fill="none"
                stroke={strokePrimary}
                strokeWidth="2"
              />
              <line x1="84" y1="146" x2="556" y2="146" stroke={strokeMuted} />
              <line x1="236" y1="76" x2="236" y2="296" stroke={strokePrimary} strokeWidth="1.5" />
              <line x1="404" y1="76" x2="404" y2="296" stroke={strokePrimary} strokeWidth="1.5" />
              <rect
                x="258"
                y="174"
                width="124"
                height="122"
                fill="none"
                stroke={accent}
                strokeWidth="2"
              />
              <path
                d="M112 246 L210 246 L210 296 M430 198 L528 198 L528 296"
                fill="none"
                stroke={accent}
                strokeWidth="1.5"
              />
              <circle cx="320" cy="112" r="14" fill="none" stroke={accent} strokeWidth="1.5" />
              <text
                x="320"
                y="330"
                textAnchor="middle"
                fill={strokePrimary}
                fontSize="11"
                fontFamily="monospace"
                letterSpacing="2.5"
              >
                DESIGN-BUILD ELEVATION · STRUCTURAL &amp; MILLWORK GRID
              </text>
            </g>
          )}
        </svg>
      </div>

      <figcaption className="relative flex flex-wrap items-center justify-between gap-2 border-t border-current/10 px-4 py-2.5">
        <span className="pub-mono text-[10px] uppercase tracking-[0.14em] opacity-80">
          {label}
        </span>
        <span className="pub-mono text-[10px] uppercase tracking-[0.14em] opacity-60">
          ADG ARCHIVE
        </span>
      </figcaption>
    </figure>
  );
}
