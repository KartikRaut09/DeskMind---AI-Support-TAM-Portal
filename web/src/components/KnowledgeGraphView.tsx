import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { FileText, Network, Users } from 'lucide-react';
import { EASE, GraphResponse, PRODUCTS, runGraphApi } from '../data';
import { CountUp } from './CountUp';

interface KnowledgeGraphViewProps {
  onLiveStatus: (live: boolean) => void;
}

export function KnowledgeGraphView({ onLiveStatus }: KnowledgeGraphViewProps) {
  const [product, setProduct] = useState(PRODUCTS[0]);
  const [graph, setGraph] = useState<GraphResponse | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    runGraphApi(product).then(({ data, live }) => {
      if (!active) return;
      setGraph(data);
      onLiveStatus(live);
      setLoading(false);
    });
    return () => {
      active = false;
    };
  }, [product, onLiveStatus]);

  const accounts = (graph?.affected_accounts ?? []).slice(0, 6);
  const sections = (graph?.kb_sections ?? []).slice(0, 4);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -6 }}
      transition={{ duration: 0.28, ease: EASE }}
      className="flex flex-col gap-5"
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-[28px] leading-[1.15] font-medium tracking-[-0.02em]" style={{ color: 'var(--text)' }}>
            Knowledge graph
          </h1>
          <p className="text-[13px] mt-1" style={{ color: 'var(--text-2)' }}>
            Blast-radius links across accounts, tickets, products, KB sections, and teams
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1 p-1 rounded-[10px]" style={{ backgroundColor: 'var(--raised)', border: '1px solid var(--line)' }}>
          {PRODUCTS.map((p) => {
            const active = p === product;
            return (
              <button
                key={p}
                onClick={() => setProduct(p)}
                className="relative px-3 h-8 text-[13px] rounded-[7px] transition-colors focus-ring"
                style={{ color: active ? 'var(--text)' : 'var(--text-2)' }}
              >
                {active && (
                  <motion.span
                    layoutId="graph-product-pill"
                    transition={{ duration: 0.24, ease: EASE }}
                    className="absolute inset-0 rounded-[7px]"
                    style={{ backgroundColor: 'var(--card)', border: '1px solid var(--line-strong)' }}
                  />
                )}
                <span className="relative z-10">{p}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Stat strip — numbers only */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Affected accounts</div>
          <div className="text-[30px] leading-none font-medium mt-2">
            <CountUp value={graph?.affected_accounts.length ?? 0} />
          </div>
          <div className="text-[12px] mt-2 font-mono" style={{ color: 'var(--text-3)' }}>
            FILED → ABOUT {product}
          </div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Documented KB sections</div>
          <div className="text-[30px] leading-none font-medium mt-2">
            <CountUp value={graph?.kb_sections.length ?? 0} />
          </div>
          <div className="text-[12px] mt-2 font-mono" style={{ color: 'var(--text-3)' }}>
            DOCUMENTED_IN edges
          </div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Endpoint</div>
          <div className="text-[15px] leading-none font-mono font-medium mt-3 truncate" style={{ color: 'var(--text)' }}>
            /graph/product/{product}
          </div>
          <div className="text-[12px] mt-2.5" style={{ color: 'var(--text-3)' }}>
            {loading ? 'Loading graph' : 'NetworkX MultiDiGraph'}
          </div>
        </div>
      </div>

      {/* Main interactive graph SVG + narrow list */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="surface-card lg:col-span-8 p-5 min-h-[360px] flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Network className="w-4 h-4" strokeWidth={1.5} style={{ color: 'var(--text-3)' }} />
              <span className="text-[13px] font-medium">Topology preview</span>
            </div>
            <span className="text-[12px] font-mono" style={{ color: 'var(--text-3)' }}>
              {hovered ? hovered : 'Hover node to inspect'}
            </span>
          </div>

          <AnimatePresence mode="wait">
            <motion.svg
              key={product}
              viewBox="0 0 680 300"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.24, ease: EASE }}
              className="w-full h-[300px]"
            >
              {/* Left edges: Accounts -> Product */}
              {accounts.map((acc, i) => {
                const y = 36 + i * ((228) / Math.max(1, accounts.length - 1));
                const active = hovered === acc || hovered === product;
                return (
                  <motion.path
                    key={`e-acc-${acc}`}
                    d={`M 148 ${y} C 230 ${y}, 240 150, 290 150`}
                    fill="none"
                    stroke={active ? 'var(--accent)' : 'var(--line-strong)'}
                    strokeWidth={active ? 1.75 : 1}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.35, delay: i * 0.04, ease: EASE }}
                  />
                );
              })}

              {/* Right edges: Product -> KB Sections */}
              {sections.map((sec, i) => {
                const y = 52 + i * (196 / Math.max(1, sections.length - 1));
                const id = sec.section;
                const active = hovered === id || hovered === product;
                return (
                  <motion.path
                    key={`e-kb-${sec.section}-${i}`}
                    d={`M 390 150 C 440 150, 450 ${y}, 512 ${y}`}
                    fill="none"
                    stroke={active ? 'var(--accent)' : 'var(--line-strong)'}
                    strokeWidth={active ? 1.75 : 1}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.35, delay: 0.08 + i * 0.04, ease: EASE }}
                  />
                );
              })}

              {/* Account nodes */}
              {accounts.map((acc, i) => {
                const y = 36 + i * ((228) / Math.max(1, accounts.length - 1));
                const isActive = hovered === acc;
                return (
                  <g
                    key={`n-acc-${acc}`}
                    transform={`translate(24, ${y - 14})`}
                    onMouseEnter={() => setHovered(acc)}
                    onMouseLeave={() => setHovered(null)}
                    style={{ cursor: 'pointer' }}
                  >
                    <rect
                      width="124"
                      height="28"
                      rx="7"
                      fill={isActive ? 'var(--accent-soft)' : 'var(--raised)'}
                      stroke={isActive ? 'var(--accent)' : 'var(--line-strong)'}
                      strokeWidth="1"
                    />
                    <circle cx="14" cy="14" r="3" fill="var(--text-3)" />
                    <text
                      x="25"
                      y="18"
                      fill="var(--text)"
                      fontSize="11.5"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {acc}
                    </text>
                  </g>
                );
              })}

              {/* Center Product node */}
              <g
                transform="translate(290, 126)"
                onMouseEnter={() => setHovered(product)}
                onMouseLeave={() => setHovered(null)}
                style={{ cursor: 'pointer' }}
              >
                <rect
                  width="100"
                  height="48"
                  rx="10"
                  fill="var(--card)"
                  stroke="var(--accent)"
                  strokeWidth="1.5"
                />
                <text
                  x="50"
                  y="21"
                  textAnchor="middle"
                  fill="var(--accent)"
                  fontSize="10.5"
                  fontFamily="JetBrains Mono, monospace"
                >
                  Product
                </text>
                <text
                  x="50"
                  y="37"
                  textAnchor="middle"
                  fill="var(--text)"
                  fontSize="11.5"
                  fontWeight="500"
                  fontFamily="Inter, sans-serif"
                >
                  {product.length > 13 ? product.slice(0, 12) + '…' : product}
                </text>
              </g>

              {/* KB Section nodes */}
              {sections.map((sec, i) => {
                const y = 52 + i * (196 / Math.max(1, sections.length - 1));
                const short = sec.section.split('>').pop()?.trim() ?? sec.section;
                const label = short.length > 21 ? short.slice(0, 20) + '…' : short;
                const isActive = hovered === sec.section;
                return (
                  <g
                    key={`n-kb-${sec.section}-${i}`}
                    transform={`translate(512, ${y - 16})`}
                    onMouseEnter={() => setHovered(sec.section)}
                    onMouseLeave={() => setHovered(null)}
                    style={{ cursor: 'pointer' }}
                  >
                    <rect
                      width="150"
                      height="32"
                      rx="7"
                      fill={isActive ? 'var(--accent-soft)' : 'var(--raised)'}
                      stroke={isActive ? 'var(--accent)' : 'var(--line-strong)'}
                      strokeWidth="1"
                    />
                    <text
                      x="12"
                      y="20"
                      fill="var(--text-2)"
                      fontSize="11"
                      fontFamily="Inter, sans-serif"
                    >
                      {label}
                    </text>
                  </g>
                );
              })}
            </motion.svg>
          </AnimatePresence>
        </div>

        <div className="surface-card lg:col-span-4 p-5 flex flex-col gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2.5">
              <FileText className="w-4 h-4" strokeWidth={1.5} style={{ color: 'var(--text-3)' }} />
              <span className="text-[13px] font-medium">KB manuals linked</span>
            </div>
            <div className="flex flex-col gap-2">
              {(graph?.kb_sections ?? []).slice(0, 6).map((sec, i) => (
                <div
                  key={`${sec.path}-${sec.section}-${i}`}
                  onMouseEnter={() => setHovered(sec.section)}
                  onMouseLeave={() => setHovered(null)}
                  className="rounded-[8px] px-3 py-2 transition-colors"
                  style={{
                    backgroundColor: hovered === sec.section ? 'var(--accent-soft)' : 'var(--raised)',
                    border: `1px solid ${hovered === sec.section ? 'var(--accent)' : 'var(--line)'}`,
                  }}
                >
                  <div className="font-mono text-[11px] truncate" style={{ color: 'var(--text-3)' }}>
                    {sec.path}
                  </div>
                  <div className="text-[12px] truncate mt-0.5" style={{ color: 'var(--text)' }}>
                    {sec.section}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="pt-3" style={{ borderTop: '1px solid var(--line)' }}>
            <div className="flex items-center gap-2 mb-2">
              <Users className="w-4 h-4" strokeWidth={1.5} style={{ color: 'var(--text-3)' }} />
              <span className="text-[13px] font-medium">Sample affected accounts</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {(graph?.affected_accounts ?? []).slice(0, 12).map((acc) => (
                <span
                  key={acc}
                  className="font-mono text-[11px] px-2 py-0.5 rounded-[5px]"
                  style={{ backgroundColor: 'var(--raised)', color: 'var(--text-2)', border: '1px solid var(--line)' }}
                >
                  {acc}
                </span>
              ))}
              {(graph?.affected_accounts.length ?? 0) > 12 && (
                <span className="font-mono text-[11px] px-2 py-0.5" style={{ color: 'var(--text-3)' }}>
                  +{(graph?.affected_accounts.length ?? 0) - 12} more
                </span>
              )}
            </div>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
