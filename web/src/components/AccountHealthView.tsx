import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Check, Loader2, Quote } from 'lucide-react';
import { ACCOUNTS, AccountHealthResponse, EASE, runAccountHealthApi } from '../data';

interface AccountHealthViewProps {
  demoMode: boolean;
  onLiveStatus: (live: boolean) => void;
}

export function AccountHealthView({ demoMode, onLiveStatus }: AccountHealthViewProps) {
  const [selectedId, setSelectedId] = useState(ACCOUNTS[0].account_id);
  const [brief, setBrief] = useState<AccountHealthResponse | null>(ACCOUNTS[0].fallback);
  const [loading, setLoading] = useState(false);

  const account = ACCOUNTS.find((a) => a.account_id === selectedId) ?? ACCOUNTS[0];

  const generate = async (accountId: string) => {
    setSelectedId(accountId);
    setLoading(true);
    const { data, live } = await runAccountHealthApi(accountId, demoMode);
    onLiveStatus(live);
    setBrief(data);
    setLoading(false);
  };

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
            Account health brief
          </h1>
          <p className="text-[13px] mt-1" style={{ color: 'var(--text-2)' }}>
            Exact account_id matching across a fixed 90-day window anchored to 2026-05-22
          </p>
        </div>

        <button
          onClick={() => generate(selectedId)}
          disabled={loading}
          className="inline-flex items-center gap-2 h-9 px-4 rounded-[8px] text-[13px] font-medium transition-transform active:scale-[0.98] focus-ring"
          style={{ backgroundColor: 'var(--text)', color: 'var(--bg)' }}
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" strokeWidth={1.5} /> : null}
          {loading ? 'Generating' : 'Generate brief'}
        </button>
      </div>

      {/* Account switcher */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {ACCOUNTS.map((item) => {
          const active = item.account_id === selectedId;
          const dotColor = item.status === 'Healthy' ? 'var(--ok)' : 'var(--warn)';
          return (
            <button
              key={item.account_id}
              onClick={() => generate(item.account_id)}
              className="surface-card p-4 text-left transition-colors focus-ring"
              style={{
                borderColor: active ? 'var(--accent)' : 'var(--line)',
                backgroundColor: active ? 'var(--accent-soft)' : 'var(--card)',
              }}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px]" style={{ color: 'var(--text-3)' }}>
                  {item.account_id}
                </span>
                <span className="inline-flex items-center gap-1.5 text-[11px]" style={{ color: 'var(--text-2)' }}>
                  <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: dotColor }} />
                  {item.status}
                </span>
              </div>
              <div className="text-[14px] font-medium mt-1.5 truncate" style={{ color: 'var(--text)' }}>
                {item.company}
              </div>
              <div className="text-[12px] mt-1 font-mono tabular" style={{ color: 'var(--text-3)' }}>
                {item.arr} · {item.open_tickets} open
              </div>
            </button>
          );
        })}
      </div>

      {/* Account telemetry strip — numbers only */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Usage trend</div>
          <div className="text-[24px] leading-none font-medium mt-2">{account.trend}</div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Active seats</div>
          <div className="text-[24px] leading-none font-medium mt-2 tabular">{account.seats}</div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>NPS score</div>
          <div className="text-[24px] leading-none font-medium mt-2 tabular">{account.nps} / 10</div>
        </div>
        <div className="surface-card p-5">
          <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Renewal date</div>
          <div className="text-[24px] leading-none font-medium mt-2 tabular font-mono">{account.renewal}</div>
        </div>
      </div>

      <AnimatePresence mode="wait">
        {brief && (
          <motion.div
            key={brief.account_id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.24, ease: EASE }}
            className="grid grid-cols-1 lg:grid-cols-12 gap-4"
          >
            <div className="surface-card lg:col-span-7 p-6 flex flex-col gap-5">
              <div>
                <div className="text-[12px] mb-2" style={{ color: 'var(--text-3)' }}>Executive summary</div>
                <p className="text-[14px] leading-[1.65]" style={{ color: 'var(--text)' }}>
                  {brief.executive_summary}
                </p>
              </div>

              <div className="pt-5" style={{ borderTop: '1px solid var(--line)' }}>
                <div className="text-[12px] mb-3" style={{ color: 'var(--text-3)' }}>Identified risks & evidence</div>
                <div className="flex flex-col gap-3">
                  {brief.risks.map((risk, idx) => {
                    const color =
                      risk.severity === 'Critical'
                        ? 'var(--danger)'
                        : risk.severity === 'High'
                          ? 'var(--warn)'
                          : 'var(--text-2)';
                    const soft =
                      risk.severity === 'Critical'
                        ? 'var(--danger-soft)'
                        : risk.severity === 'High'
                          ? 'var(--warn-soft)'
                          : 'var(--raised)';
                    return (
                      <div
                        key={`${risk.risk_type}-${idx}`}
                        className="rounded-[10px] p-4"
                        style={{ backgroundColor: 'var(--raised)', border: '1px solid var(--line)' }}
                      >
                        <div className="flex items-center justify-between gap-2 mb-1.5">
                          <span className="text-[13px] font-medium" style={{ color: 'var(--text)' }}>
                            {risk.risk_type}
                          </span>
                          <span
                            className="font-mono text-[11px] px-2 py-0.5 rounded-[5px]"
                            style={{ backgroundColor: soft, color }}
                          >
                            {risk.severity}
                          </span>
                        </div>
                        <p className="text-[13px]" style={{ color: 'var(--text-2)' }}>
                          {risk.explanation}
                        </p>
                        {risk.ticket_id && risk.evidence_quote && (
                          <div
                            className="mt-3 rounded-[8px] px-3 py-2.5 flex items-start gap-2.5"
                            style={{ backgroundColor: 'var(--card)', border: '1px solid var(--line)' }}
                          >
                            <Quote className="w-3.5 h-3.5 shrink-0 mt-0.5" strokeWidth={1.5} style={{ color: 'var(--text-3)' }} />
                            <div className="min-w-0 flex-1">
                              <div className="text-[12px]" style={{ color: 'var(--text)' }}>
                                "{risk.evidence_quote}"
                              </div>
                              <div className="flex items-center gap-2 mt-1.5">
                                <span className="font-mono text-[11px]" style={{ color: 'var(--text-3)' }}>
                                  {risk.ticket_id}
                                </span>
                                <span
                                  className="inline-flex items-center gap-1 font-mono text-[11px]"
                                  style={{ color: 'var(--ok)' }}
                                >
                                  <Check className="w-3 h-3" strokeWidth={1.5} />
                                  verbatim verified
                                </span>
                              </div>
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            <div className="surface-card lg:col-span-5 p-6 flex flex-col gap-4">
              <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Recommended QBR talking points</div>
              <div className="flex flex-col gap-3">
                {brief.talking_points.map((point, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-3 pb-3"
                    style={{ borderBottom: idx < brief.talking_points.length - 1 ? '1px solid var(--line)' : 'none' }}
                  >
                    <span className="font-mono text-[11px] mt-0.5 tabular" style={{ color: 'var(--text-3)' }}>
                      0{idx + 1}
                    </span>
                    <span className="text-[13px] leading-[1.55]" style={{ color: 'var(--text)' }}>
                      {point}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
