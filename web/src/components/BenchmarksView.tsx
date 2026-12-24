import { motion } from 'framer-motion';
import { EASE, LIVE_BASELINE, RETRIEVAL_BENCHMARK } from '../data';
import { CountUp } from './CountUp';

export function BenchmarksView() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -6 }}
      transition={{ duration: 0.28, ease: EASE }}
      className="flex flex-col gap-5"
    >
      <div>
        <h1 className="text-[28px] leading-[1.15] font-medium tracking-[-0.02em]" style={{ color: 'var(--text)' }}>
          Benchmarks & audit
        </h1>
        <p className="text-[13px] mt-1" style={{ color: 'var(--text-2)' }}>
          Measured repository results — offline regression checks are labelled separately from live model quality
        </p>
      </div>

      {/* Stat row — numbers only */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Live baseline avg</div>
          <div className="text-[30px] leading-none font-medium mt-2">
            <CountUp value={LIVE_BASELINE.overall} decimals={4} />
          </div>
          <div className="text-[12px] mt-2" style={{ color: 'var(--text-3)' }}>
            {LIVE_BASELINE.passed} / {LIVE_BASELINE.total} passed (prior Groq run)
          </div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Offline test suite</div>
          <div className="text-[30px] leading-none font-medium mt-2">
            <CountUp value={LIVE_BASELINE.tests} />
          </div>
          <div className="text-[12px] mt-2" style={{ color: 'var(--text-3)' }}>
            0 failed in clean clone
          </div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Code coverage</div>
          <div className="text-[30px] leading-none font-medium mt-2">
            <CountUp value={LIVE_BASELINE.coverage} decimals={2} suffix="%" />
          </div>
          <div className="text-[12px] mt-2" style={{ color: 'var(--text-3)' }}>
            +13.77 pts vs 67% baseline
          </div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Offline regression gate</div>
          <div className="text-[30px] leading-none font-medium mt-2">
            <CountUp value={LIVE_BASELINE.offlineGate} decimals={4} />
          </div>
          <div className="text-[12px] mt-2" style={{ color: 'var(--text-3)' }}>
            mocked LLM (not live quality)
          </div>
        </div>
      </div>

      {/* Main retrieval comparison chart + narrow decisions ledger */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="surface-card lg:col-span-7 p-6">
          <div className="flex items-baseline justify-between gap-2 mb-1">
            <span className="text-[14px] font-medium" style={{ color: 'var(--text)' }}>
              Retrieval comparison (124 queries)
            </span>
            <span className="font-mono text-[11px]" style={{ color: 'var(--text-3)' }}>
              intfloat/multilingual-e5-small
            </span>
          </div>
          <p className="text-[12px] mb-6" style={{ color: 'var(--text-3)' }}>
            TF-IDF kept in production to avoid ~2 GB PyTorch overhead for +0.0108 MRR@3 and −0.0081 Recall@3
          </p>

          <div className="flex flex-col gap-5">
            {RETRIEVAL_BENCHMARK.map((row, idx) => (
              <div key={row.method} className="flex flex-col gap-2">
                <div className="flex items-center justify-between text-[13px]">
                  <span style={{ color: row.kept ? 'var(--text)' : 'var(--text-2)', fontWeight: row.kept ? 500 : 400 }}>
                    {row.method}
                  </span>
                  <div className="flex items-center gap-4 font-mono text-[12px] tabular">
                    <span style={{ color: 'var(--text-3)' }}>R@3 {row.recall3.toFixed(4)}</span>
                    <span style={{ color: row.kept ? 'var(--accent)' : 'var(--text-2)' }}>
                      MRR@3 {row.mrr3.toFixed(4)}
                    </span>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="h-2.5 rounded-[4px] overflow-hidden" style={{ backgroundColor: 'var(--raised)' }}>
                    <motion.div
                      initial={{ scaleX: 0 }}
                      animate={{ scaleX: row.recall3 }}
                      transition={{ duration: 0.65, delay: idx * 0.08, ease: EASE }}
                      style={{
                        originX: 0,
                        height: '100%',
                        backgroundColor: row.kept ? 'var(--accent)' : 'var(--text-3)',
                        opacity: row.kept ? 1 : 0.45,
                      }}
                    />
                  </div>
                  <div className="h-2.5 rounded-[4px] overflow-hidden" style={{ backgroundColor: 'var(--raised)' }}>
                    <motion.div
                      initial={{ scaleX: 0 }}
                      animate={{ scaleX: row.mrr3 }}
                      transition={{ duration: 0.65, delay: 0.08 + idx * 0.08, ease: EASE }}
                      style={{
                        originX: 0,
                        height: '100%',
                        backgroundColor: row.kept ? 'var(--accent)' : 'var(--text-3)',
                        opacity: row.kept ? 0.72 : 0.35,
                      }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="flex items-center justify-between mt-6 pt-4 text-[11px] font-mono" style={{ borderTop: '1px solid var(--line)', color: 'var(--text-3)' }}>
            <span>Left bar: Recall@3</span>
            <span>Right bar: MRR@3</span>
          </div>
        </div>

        <div className="surface-card lg:col-span-5 p-6 flex flex-col gap-4">
          <div className="text-[14px] font-medium" style={{ color: 'var(--text)' }}>
            Honest evaluation status
          </div>

          <div className="flex flex-col gap-3">
            <div className="rounded-[10px] p-4" style={{ backgroundColor: 'var(--raised)', border: '1px solid var(--line)' }}>
              <div className="flex items-center justify-between text-[12px]">
                <span style={{ color: 'var(--text-2)' }}>Golden set human review</span>
                <span className="font-mono tabular" style={{ color: 'var(--text-3)' }}>
                  {LIVE_BASELINE.goldenReviewed} / {LIVE_BASELINE.goldenTotal}
                </span>
              </div>
              <div className="h-1.5 rounded-[3px] mt-2.5" style={{ backgroundColor: 'var(--line)' }} />
              <div className="text-[12px] mt-2" style={{ color: 'var(--text-3)' }}>
                No live F1 claimed until drafted labels are reviewed
              </div>
            </div>

            <div className="rounded-[10px] p-4" style={{ backgroundColor: 'var(--raised)', border: '1px solid var(--line)' }}>
              <div className="flex items-center justify-between text-[12px]">
                <span style={{ color: 'var(--text-2)' }}>LLM-judge hand scores</span>
                <span className="font-mono tabular" style={{ color: 'var(--text-3)' }}>
                  {LIVE_BASELINE.judgeSamples} / 20
                </span>
              </div>
              <div className="h-1.5 rounded-[3px] mt-2.5" style={{ backgroundColor: 'var(--line)' }} />
              <div className="text-[12px] mt-2" style={{ color: 'var(--text-3)' }}>
                Rubric & agreement math tested in unit tests
              </div>
            </div>
          </div>

          <div className="pt-2 text-[12px] font-mono leading-[1.7]" style={{ borderTop: '1px solid var(--line)', color: 'var(--text-3)' }}>
            <div>ruff check . → clean</div>
            <div>vulture app tests scripts → clean</div>
            <div>deptry . → clean</div>
            <div>git blob secret scan → zero hits</div>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
