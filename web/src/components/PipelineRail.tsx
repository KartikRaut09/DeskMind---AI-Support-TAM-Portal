import { motion } from 'framer-motion';
import { Check, AlertTriangle, ArrowRight } from 'lucide-react';
import { EASE, TriageResponse } from '../data';

const NODES = [
  { id: 'normalize', label: 'normalize', meta: 'Pydantic v2' },
  { id: 'retrieve', label: 'retrieve', meta: 'TF-IDF top-3' },
  { id: 'triage', label: 'triage', meta: 'LLM JSON' },
  { id: 'ground_check', label: 'ground_check', meta: 'score ≥ 0.20' },
  { id: 'route', label: 'route', meta: 'SLA rules' },
  { id: 'review_gate', label: 'review_gate', meta: 'SQL queue' },
];

interface PipelineRailProps {
  activeStep: number; // -1 idle, 0..5 running, 6 done
  result: TriageResponse | null;
  needsReview: boolean;
}

export function PipelineRail({ activeStep, result, needsReview }: PipelineRailProps) {
  const stepDetail = (id: string): string => {
    if (!result || activeStep < 6) {
      return NODES.find((n) => n.id === id)?.meta ?? '';
    }
    switch (id) {
      case 'normalize':
        return result.ticket_id;
      case 'retrieve':
        return result.knowledge_base.score != null
          ? `score ${result.knowledge_base.score.toFixed(4)}`
          : 'no match ≥ 0.20';
      case 'triage':
        return `${result.category} · ${result.urgency}`;
      case 'ground_check':
        return result.known_issue ? 'verified' : 'ungrounded';
      case 'route':
        return result.recommended_team;
      case 'review_gate':
        return needsReview ? 'queued' : 'cleared';
      default:
        return '';
    }
  };

  return (
    <div className="surface-card p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-[13px] font-medium" style={{ color: 'var(--text)' }}>
            LangGraph triage pipeline
          </span>
          <span className="font-mono text-[11px]" style={{ color: 'var(--text-3)' }}>
            MemorySaver checkpointer
          </span>
        </div>
        {activeStep >= 6 && (
          <motion.span
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.24, ease: EASE }}
            className="inline-flex items-center gap-1.5 font-mono text-[11px] px-2 py-0.5 rounded-[5px]"
            style={{
              backgroundColor: needsReview ? 'var(--warn-soft)' : 'var(--ok-soft)',
              color: needsReview ? 'var(--warn)' : 'var(--ok)',
            }}
          >
            {needsReview ? <AlertTriangle className="w-3 h-3" strokeWidth={1.5} /> : <Check className="w-3 h-3" strokeWidth={1.5} />}
            {needsReview ? 'human_review_queue' : 'auto-cleared'}
          </motion.span>
        )}
      </div>

      <div className="grid grid-cols-2 md:grid-cols-6 gap-2">
        {NODES.map((node, index) => {
          const isRunning = activeStep === index;
          const isDone = activeStep > index;
          const isFlagged = index === 5 && activeStep >= 6 && needsReview;
          const borderColor = isFlagged
            ? 'var(--warn)'
            : isRunning
              ? 'var(--accent)'
              : isDone
                ? 'var(--line-strong)'
                : 'var(--line)';
          const bgColor = isFlagged
            ? 'var(--warn-soft)'
            : isRunning
              ? 'var(--accent-soft)'
              : isDone
                ? 'var(--raised)'
                : 'transparent';

          return (
            <motion.div
              key={node.id}
              initial={false}
              animate={{
                borderColor,
                backgroundColor: bgColor,
                opacity: activeStep === -1 ? 0.72 : isDone || isRunning ? 1 : 0.45,
              }}
              transition={{ duration: 0.2, ease: EASE }}
              className="relative rounded-[8px] border px-3 py-2.5 flex flex-col gap-1 min-w-0"
            >
              <div className="flex items-center justify-between gap-1">
                <span className="font-mono text-[11px] truncate" style={{ color: 'var(--text)' }}>
                  {node.label}
                </span>
                {isDone && !isFlagged && (
                  <Check className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} style={{ color: 'var(--ok)' }} />
                )}
                {isFlagged && (
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} style={{ color: 'var(--warn)' }} />
                )}
                {isRunning && (
                  <motion.span
                    layoutId="pipeline-active-dot"
                    className="w-1.5 h-1.5 rounded-full shrink-0"
                    style={{ backgroundColor: 'var(--accent)' }}
                    transition={{ type: 'spring', stiffness: 420, damping: 32 }}
                  />
                )}
              </div>
              <span className="font-mono text-[11px] truncate tabular" style={{ color: 'var(--text-3)' }}>
                {stepDetail(node.id)}
              </span>
              {index < NODES.length - 1 && (
                <ArrowRight
                  className="hidden md:block absolute -right-[11px] top-1/2 -translate-y-1/2 w-3 h-3 z-10"
                  strokeWidth={1.5}
                  style={{ color: isDone ? 'var(--text-2)' : 'var(--text-3)' }}
                />
              )}
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
