import { useCallback, useEffect, useState } from 'react';
import { AnimatePresence, MotionConfig, motion } from 'framer-motion';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Check,
  Copy,
  Inbox,
  Loader2,
  Moon,
  Network,
  Sun,
} from 'lucide-react';
import {
  EASE,
  ReviewItem,
  SAMPLE_TICKETS,
  TriageResponse,
  ViewId,
  checkApiHealth,
  runTriageApi,
} from './data';
import { PipelineRail } from './components/PipelineRail';
import { AccountHealthView } from './components/AccountHealthView';
import { KnowledgeGraphView } from './components/KnowledgeGraphView';
import { BenchmarksView } from './components/BenchmarksView';

const NAV_ITEMS: { id: ViewId; label: string; icon: typeof Inbox; key: string }[] = [
  { id: 'triage', label: 'Ticket triage', icon: Inbox, key: '1' },
  { id: 'health', label: 'Account health', icon: Activity, key: '2' },
  { id: 'graph', label: 'Knowledge graph', icon: Network, key: '3' },
  { id: 'benchmarks', label: 'Benchmarks', icon: BarChart3, key: '4' },
];

export default function App() {
  const [view, setView] = useState<ViewId>('triage');
  const [dark, setDark] = useState(true);
  const [demoMode, setDemoMode] = useState(true);
  const [apiOnline, setApiOnline] = useState(false);

  // Triage desk state
  const [subject, setSubject] = useState(SAMPLE_TICKETS[0].subject);
  const [body, setBody] = useState(SAMPLE_TICKETS[0].body);
  const [activePreset, setActivePreset] = useState(SAMPLE_TICKETS[0].id);
  const [pipelineStep, setPipelineStep] = useState(-1);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<TriageResponse | null>(null);
  const [needsReview, setNeedsReview] = useState(false);
  const [reviewQueue, setReviewQueue] = useState<ReviewItem[]>([]);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  useEffect(() => {
    checkApiHealth().then(setApiOnline);
  }, []);

  const handleLiveStatus = useCallback((live: boolean) => {
    setApiOnline(live);
  }, []);

  const runTriage = useCallback(async () => {
    if (!subject.trim() || !body.trim() || submitting) return;
    setSubmitting(true);
    setResult(null);
    setNeedsReview(false);
    setPipelineStep(0);

    // Kick off real API call while stepping the LangGraph rail smoothly
    const apiPromise = runTriageApi(subject.trim(), body.trim(), demoMode);

    for (let step = 0; step < 5; step++) {
      setPipelineStep(step);
      await new Promise((r) => setTimeout(r, step === 2 ? 260 : 140));
    }

    const { data, live } = await apiPromise;
    setApiOnline(live);

    const flagged = data.urgency === 'P1' || !data.known_issue;
    setResult(data);
    setNeedsReview(flagged);
    setPipelineStep(6);
    setSubmitting(false);

    if (flagged) {
      setReviewQueue((prev) => [
        {
          ticket_id: data.ticket_id,
          subject: subject.trim(),
          reason: data.urgency === 'P1' ? 'p1_escalation' : 'kb_grounding_failed',
          urgency: data.urgency,
          team: data.recommended_team,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
        ...prev.filter((item) => item.ticket_id !== data.ticket_id),
      ]);
    }
  }, [subject, body, demoMode, submitting]);

  // Keyboard shortcuts: 1-4 views, Cmd/Ctrl+Enter submit triage
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const inField = target?.tagName === 'INPUT' || target?.tagName === 'TEXTAREA';
      if ((e.metaKey || e.ctrlKey) && e.key === 'Enter' && view === 'triage') {
        e.preventDefault();
        runTriage();
        return;
      }
      if (!inField && !e.metaKey && !e.ctrlKey && !e.altKey) {
        const hit = NAV_ITEMS.find((item) => item.key === e.key);
        if (hit) setView(hit.id);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [view, runTriage]);

  const copyResponse = () => {
    if (!result) return;
    navigator.clipboard.writeText(result.first_response);
    setCopied(true);
    setTimeout(() => setCopied(false), 1400);
  };

  const urgencyStyle = (u: string) => {
    if (u === 'P1') return { bg: 'var(--danger-soft)', color: 'var(--danger)' };
    if (u === 'P2') return { bg: 'var(--warn-soft)', color: 'var(--warn)' };
    return { bg: 'var(--raised)', color: 'var(--text-2)' };
  };

  return (
    <MotionConfig reducedMotion="user">
      <div className="min-h-screen flex flex-col md:flex-row">
        {/* Sidebar */}
        <aside
          className="w-full md:w-[248px] shrink-0 flex flex-col p-4 md:min-h-screen md:sticky md:top-0 md:h-screen"
          style={{ backgroundColor: 'var(--sidebar)', borderRight: '1px solid var(--line)' }}
        >
          {/* Wordmark — DeskMind converging-route mark */}
          <div className="flex items-center justify-between px-2 h-9 mb-6">
            <div className="flex items-center gap-2.5">
              <svg width="20" height="20" viewBox="0 0 100 100" fill="none" aria-hidden="true">
                <rect x="8" y="8" width="84" height="84" rx="22" fill={dark ? '#EDEDED' : '#171717'} />
                <path d="M25 25H49L62 43H25V25Z" fill={dark ? '#141415' : '#FAFAFA'} />
                <path d="M25 57H62L49 75H25V57Z" fill={dark ? '#141415' : '#FAFAFA'} />
                <rect x="59" y="42" width="16" height="16" rx="3.5" fill={dark ? '#3B82F6' : '#1D4ED8'} />
              </svg>
              <span className="text-[16px] font-medium tracking-[-0.01em]" style={{ color: 'var(--text)' }}>
                DeskMind
              </span>
            </div>
            <span className="font-mono text-[11px]" style={{ color: 'var(--text-3)' }}>
              v2.0
            </span>
          </div>

          <div className="text-[12px] px-2 mb-2" style={{ color: 'var(--text-3)' }}>
            Workspace
          </div>
          <nav className="flex flex-row md:flex-col gap-1 overflow-x-auto pb-2 md:pb-0">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = view === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setView(item.id)}
                  className="relative flex items-center justify-between h-[34px] px-2.5 rounded-[8px] text-[13px] whitespace-nowrap transition-colors focus-ring shrink-0"
                  style={{ color: active ? 'var(--text)' : 'var(--text-2)', fontWeight: active ? 500 : 400 }}
                >
                  {active && (
                    <motion.span
                      layoutId="sidebar-active"
                      transition={{ duration: 0.22, ease: EASE }}
                      className="absolute inset-0 rounded-[8px]"
                      style={{
                        backgroundColor: 'var(--raised)',
                        border: '1px solid var(--line)',
                        boxShadow: dark ? 'inset 0 1px 0 rgba(255,255,255,0.06)' : 'none',
                      }}
                    />
                  )}
                  <span className="relative z-10 flex items-center gap-2.5">
                    <Icon
                      className="w-4 h-4 shrink-0"
                      strokeWidth={1.5}
                      style={{ color: active ? 'var(--text)' : 'var(--text-3)' }}
                    />
                    {item.label}
                  </span>
                  <span className="relative z-10 hidden md:inline keycap">{item.key}</span>
                </button>
              );
            })}
          </nav>

          {/* Runtime status */}
          <div className="hidden md:flex flex-col gap-3 mt-auto pt-4" style={{ borderTop: '1px solid var(--line)' }}>
            <div className="flex items-center justify-between px-2 text-[12px]">
              <span style={{ color: 'var(--text-3)' }}>Backend API</span>
              <span className="inline-flex items-center gap-1.5" style={{ color: 'var(--text-2)' }}>
                <span
                  className="w-1.5 h-1.5 rounded-full"
                  style={{ backgroundColor: apiOnline ? 'var(--ok)' : 'var(--warn)' }}
                />
                {apiOnline ? 'Connected' : 'Static demo'}
              </span>
            </div>

            <button
              onClick={() => setDemoMode((d) => !d)}
              className="flex items-center justify-between px-2 h-8 rounded-[8px] text-[12px] transition-colors focus-ring"
              style={{ color: 'var(--text-2)', backgroundColor: 'transparent' }}
            >
              <span>Offline mock mode</span>
              <span
                className="w-7 h-4 rounded-full p-0.5 flex items-center transition-colors"
                style={{ backgroundColor: demoMode ? 'var(--accent)' : 'var(--line-strong)' }}
              >
                <motion.span
                  layout
                  transition={{ duration: 0.16, ease: EASE }}
                  className="w-3 h-3 rounded-full"
                  style={{
                    backgroundColor: '#fff',
                    marginLeft: demoMode ? '12px' : '0px',
                  }}
                />
              </span>
            </button>

            <button
              onClick={() => setDark((d) => !d)}
              className="flex items-center justify-between px-2 h-8 rounded-[8px] text-[12px] transition-colors hover:opacity-90 focus-ring"
              style={{ color: 'var(--text-2)', border: '1px solid var(--line)' }}
            >
              <span>{dark ? 'Dark graphite' : 'Light paper'}</span>
              {dark ? <Sun className="w-3.5 h-3.5" strokeWidth={1.5} /> : <Moon className="w-3.5 h-3.5" strokeWidth={1.5} />}
            </button>
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 min-w-0 px-6 py-7 lg:px-8 lg:py-8 max-w-[1440px]">
          <AnimatePresence mode="wait">
            {view === 'triage' && (
              <motion.div
                key="triage"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.28, ease: EASE }}
                className="flex flex-col gap-5"
              >
                <div className="flex flex-wrap items-end justify-between gap-4">
                  <div>
                    <h1 className="text-[28px] leading-[1.15] font-medium tracking-[-0.02em]" style={{ color: 'var(--text)' }}>
                      Ticket triage
                    </h1>
                    <p className="text-[13px] mt-1" style={{ color: 'var(--text-2)' }}>
                      Constrained LLM classification with independent KB grounding and deterministic SLA routing
                    </p>
                  </div>
                  <div className="flex items-center gap-2 text-[12px]" style={{ color: 'var(--text-3)' }}>
                    <span className="keycap">⌘</span>
                    <span className="keycap">↵</span>
                    <span>Run triage</span>
                  </div>
                </div>

                {/* Live LangGraph Pipeline Rail */}
                <PipelineRail activeStep={pipelineStep} result={result} needsReview={needsReview} />

                {/* Workspace Grid */}
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
                  {/* Composer */}
                  <div className="surface-card lg:col-span-5 p-5 flex flex-col gap-4">
                    <div>
                      <div className="text-[12px] mb-2" style={{ color: 'var(--text-3)' }}>
                        Sample tickets
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {SAMPLE_TICKETS.map((sample) => {
                          const active = activePreset === sample.id;
                          return (
                            <button
                              key={sample.id}
                              onClick={() => {
                                setActivePreset(sample.id);
                                setSubject(sample.subject);
                                setBody(sample.body);
                              }}
                              className="px-2.5 h-7 rounded-[6px] text-[12px] transition-colors focus-ring"
                              style={{
                                backgroundColor: active ? 'var(--accent-soft)' : 'var(--raised)',
                                color: active ? 'var(--accent)' : 'var(--text-2)',
                                border: `1px solid ${active ? 'var(--accent)' : 'var(--line)'}`,
                              }}
                            >
                              {sample.label}
                            </button>
                          );
                        })}
                      </div>
                    </div>

                    <div className="flex flex-col gap-1.5">
                      <label htmlFor="ticket-subject" className="text-[12px]" style={{ color: 'var(--text-3)' }}>
                        Subject
                      </label>
                      <input
                        id="ticket-subject"
                        value={subject}
                        onChange={(e) => setSubject(e.target.value)}
                        className="w-full h-9 px-3 rounded-[8px] text-[13px] focus-ring"
                        style={{
                          backgroundColor: 'var(--raised)',
                          color: 'var(--text)',
                          border: '1px solid var(--line)',
                        }}
                      />
                    </div>

                    <div className="flex flex-col gap-1.5">
                      <label htmlFor="ticket-body" className="text-[12px]" style={{ color: 'var(--text-3)' }}>
                        Body
                      </label>
                      <textarea
                        id="ticket-body"
                        rows={6}
                        value={body}
                        onChange={(e) => setBody(e.target.value)}
                        className="w-full px-3 py-2.5 rounded-[8px] text-[13px] leading-[1.55] resize-y focus-ring"
                        style={{
                          backgroundColor: 'var(--raised)',
                          color: 'var(--text)',
                          border: '1px solid var(--line)',
                        }}
                      />
                    </div>

                    <button
                      onClick={runTriage}
                      disabled={submitting || !subject.trim() || !body.trim()}
                      className="h-9 px-4 rounded-[8px] text-[13px] font-medium inline-flex items-center justify-center gap-2 transition-transform active:scale-[0.98] disabled:opacity-50 focus-ring"
                      style={{ backgroundColor: 'var(--text)', color: 'var(--bg)' }}
                    >
                      {submitting && <Loader2 className="w-4 h-4 animate-spin" strokeWidth={1.5} />}
                      {submitting ? 'Running pipeline' : 'Analyze ticket'}
                    </button>
                  </div>

                  {/* Output + Review Queue */}
                  <div className="lg:col-span-7 flex flex-col gap-4">
                    <div className="surface-card p-6 min-h-[296px] flex flex-col justify-center">
                      <AnimatePresence mode="wait">
                        {!result ? (
                          <motion.div
                            key="empty"
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                            className="text-center py-10"
                          >
                            <div className="text-[14px] font-medium" style={{ color: 'var(--text-2)' }}>
                              {submitting ? 'Evaluating guardrails and routing' : 'Ready to triage'}
                            </div>
                            <p className="text-[12px] mt-1" style={{ color: 'var(--text-3)' }}>
                              Run a ticket to inspect its KB grounding score, SLA team assignment, and draft reply
                            </p>
                          </motion.div>
                        ) : (
                          <motion.div
                            key={result.ticket_id}
                            initial={{ opacity: 0, y: 6 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0 }}
                            transition={{ duration: 0.24, ease: EASE }}
                            className="flex flex-col gap-5"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-3">
                              <div className="flex items-center gap-2.5">
                                <span className="font-mono text-[12px] px-2 py-0.5 rounded-[5px]" style={{ backgroundColor: 'var(--raised)', border: '1px solid var(--line)', color: 'var(--text-2)' }}>
                                  {result.ticket_id}
                                </span>
                                <span
                                  className="font-mono text-[12px] px-2 py-0.5 rounded-[5px]"
                                  style={{ backgroundColor: urgencyStyle(result.urgency).bg, color: urgencyStyle(result.urgency).color }}
                                >
                                  {result.urgency}
                                </span>
                              </div>
                              <span className="text-[13px] font-medium" style={{ color: 'var(--accent)' }}>
                                {result.recommended_team}
                              </span>
                            </div>

                            <div className="grid grid-cols-3 gap-4 pt-3" style={{ borderTop: '1px solid var(--line)' }}>
                              <div>
                                <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Product</div>
                                <div className="text-[14px] font-medium mt-0.5">{result.product}</div>
                              </div>
                              <div>
                                <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Area</div>
                                <div className="text-[14px] font-medium mt-0.5">{result.product_area}</div>
                              </div>
                              <div>
                                <div className="text-[12px]" style={{ color: 'var(--text-3)' }}>Category</div>
                                <div className="text-[14px] font-medium mt-0.5">{result.category}</div>
                              </div>
                            </div>

                            {/* KB Grounding block */}
                            <div
                              className="rounded-[10px] px-4 py-3 flex items-start justify-between gap-3"
                              style={{ backgroundColor: 'var(--raised)', border: '1px solid var(--line)' }}
                            >
                              <div className="min-w-0">
                                <div className="flex items-center gap-2 text-[12px] font-medium">
                                  {result.known_issue ? (
                                    <Check className="w-3.5 h-3.5" strokeWidth={1.5} style={{ color: 'var(--ok)' }} />
                                  ) : (
                                    <AlertTriangle className="w-3.5 h-3.5" strokeWidth={1.5} style={{ color: 'var(--warn)' }} />
                                  )}
                                  <span>
                                    {result.known_issue ? 'Known issue verified' : 'No KB match above 0.20 threshold'}
                                  </span>
                                </div>
                                {result.knowledge_base.path && (
                                  <div className="font-mono text-[11px] mt-1 truncate" style={{ color: 'var(--text-3)' }}>
                                    {result.knowledge_base.path} · {result.knowledge_base.section}
                                  </div>
                                )}
                              </div>
                              {result.knowledge_base.score != null && (
                                <span className="font-mono text-[11px] tabular shrink-0" style={{ color: 'var(--text-2)' }}>
                                  {result.knowledge_base.score.toFixed(4)}
                                </span>
                              )}
                            </div>

                            <div>
                              <div className="text-[12px] mb-1" style={{ color: 'var(--text-3)' }}>Reasoning</div>
                              <p className="text-[13px] leading-[1.6]" style={{ color: 'var(--text-2)' }}>
                                {result.reasoning}
                              </p>
                            </div>

                            <div className="pt-4" style={{ borderTop: '1px solid var(--line)' }}>
                              <div className="flex items-center justify-between mb-1.5">
                                <span className="text-[12px]" style={{ color: 'var(--text-3)' }}>Draft first response</span>
                                <button
                                  onClick={copyResponse}
                                  className="inline-flex items-center gap-1.5 text-[12px] px-2 h-6 rounded-[5px] transition-colors focus-ring"
                                  style={{ backgroundColor: 'var(--raised)', color: 'var(--text-2)', border: '1px solid var(--line)' }}
                                >
                                  {copied ? <Check className="w-3 h-3" strokeWidth={1.5} /> : <Copy className="w-3 h-3" strokeWidth={1.5} />}
                                  {copied ? 'Copied' : 'Copy'}
                                </button>
                              </div>
                              <p className="text-[13px] leading-[1.6]" style={{ color: 'var(--text)' }}>
                                {result.first_response}
                              </p>
                            </div>
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </div>

                    {/* Human review queue */}
                    <div className="surface-card p-5">
                      <div className="flex items-center justify-between mb-3">
                        <span className="text-[13px] font-medium" style={{ color: 'var(--text)' }}>
                          Human review queue
                        </span>
                        <span className="font-mono text-[11px] tabular" style={{ color: 'var(--text-3)' }}>
                          {reviewQueue.length} pending
                        </span>
                      </div>
                      {reviewQueue.length === 0 ? (
                        <p className="text-[12px]" style={{ color: 'var(--text-3)' }}>
                          Tickets failing KB grounding or escalated to P1 appear here automatically
                        </p>
                      ) : (
                        <div className="flex flex-col gap-2">
                          {reviewQueue.map((item) => (
                            <motion.div
                              key={item.ticket_id}
                              initial={{ opacity: 0, y: 4 }}
                              animate={{ opacity: 1, y: 0 }}
                              transition={{ duration: 0.2, ease: EASE }}
                              className="flex items-center justify-between gap-3 px-3 py-2 rounded-[8px]"
                              style={{ backgroundColor: 'var(--raised)', border: '1px solid var(--line)' }}
                            >
                              <div className="min-w-0">
                                <div className="text-[13px] truncate" style={{ color: 'var(--text)' }}>
                                  {item.subject}
                                </div>
                                <div className="font-mono text-[11px] mt-0.5" style={{ color: 'var(--text-3)' }}>
                                  {item.ticket_id} · {item.team} · {item.timestamp}
                                </div>
                              </div>
                              <span
                                className="font-mono text-[11px] px-2 py-0.5 rounded-[5px] shrink-0"
                                style={{
                                  backgroundColor: item.reason === 'p1_escalation' ? 'var(--danger-soft)' : 'var(--warn-soft)',
                                  color: item.reason === 'p1_escalation' ? 'var(--danger)' : 'var(--warn)',
                                }}
                              >
                                {item.reason}
                              </span>
                            </motion.div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </motion.div>
            )}

            {view === 'health' && (
              <AccountHealthView key="health" demoMode={demoMode} onLiveStatus={handleLiveStatus} />
            )}

            {view === 'graph' && (
              <KnowledgeGraphView key="graph" onLiveStatus={handleLiveStatus} />
            )}

            {view === 'benchmarks' && <BenchmarksView key="benchmarks" />}
          </AnimatePresence>
        </main>
      </div>
    </MotionConfig>
  );
}
