export type Urgency = 'P1' | 'P2' | 'P3' | 'P4';
export type ViewId = 'triage' | 'health' | 'graph' | 'benchmarks';

export interface TriageResponse {
  ticket_id: string;
  product: string;
  product_area: string;
  category: string;
  urgency: Urgency;
  reasoning: string;
  known_issue: boolean;
  knowledge_base: {
    matched: boolean;
    path: string | null;
    section: string | null;
    score: number | null;
  };
  recommended_team: string;
  first_response: string;
}

export interface AccountRisk {
  risk_type: string;
  severity: 'Low' | 'Medium' | 'High' | 'Critical';
  explanation: string;
  ticket_id: string | null;
  evidence_quote: string | null;
}

export interface AccountHealthResponse {
  account_id: string;
  executive_summary: string;
  risks: AccountRisk[];
  talking_points: string[];
}

export interface GraphResponse {
  product: string;
  affected_accounts: string[];
  kb_sections: { path: string; section: string }[];
}

export interface ReviewItem {
  ticket_id: string;
  subject: string;
  reason: 'kb_grounding_failed' | 'p1_escalation';
  urgency: Urgency;
  team: string;
  timestamp: string;
}

export const EASE: [number, number, number, number] = [0.22, 1, 0.36, 1];

export const SAMPLE_TICKETS = [
  {
    id: 'webhook',
    label: 'CloudSync webhook failure',
    tag: 'P2 · Integration',
    subject: 'Webhook from CloudSync not reaching Snowflake',
    body: "Our CloudSync webhooks are not being delivered to Snowflake. We've verified the endpoint is reachable and the secret is correctly configured. Last successful delivery: last week. Failed deliveries since: 9175.",
    fallback: {
      ticket_id: 'LOCAL-9AE2572012',
      product: 'CloudSync',
      product_area: 'Integrations',
      category: 'Integration',
      urgency: 'P2' as Urgency,
      reasoning:
        'Ticket reports CloudSync webhook delivery failures to Snowflake affecting 9,175 events despite a reachable endpoint.',
      known_issue: true,
      knowledge_base: {
        matched: true,
        path: 'troubleshooting/performance-and-integrations.md',
        section: 'Troubleshooting: Integration Issues > Snowflake Integration: Common Issues',
        score: 0.2117,
      },
      recommended_team: 'Integrations Support',
      first_response:
        'We are investigating the CloudSync webhook delivery failures to Snowflake. While our integrations team reviews your delivery logs, please confirm IP allowlisting matches our Snowflake integration guide.',
    },
  },
  {
    id: 'sso',
    label: 'WorkflowEngine SSO outage',
    tag: 'P2 · Bug',
    subject: 'SSO configuration not working for new users — WorkflowEngine',
    body: "We set up SSO for WorkflowEngine last month and it works for existing users, but new joiners can't authenticate. Error: INVALID_CONFIGURATION: missing required field 'endpoint'. IDP: Azure AD. Plan: Professional.",
    fallback: {
      ticket_id: 'TKT-10042',
      product: 'WorkflowEngine',
      product_area: 'Error Handling',
      category: 'Bug',
      urgency: 'P2' as Urgency,
      reasoning:
        'New Azure AD users fail SAML SSO authentication with INVALID_CONFIGURATION missing required endpoint field.',
      known_issue: true,
      knowledge_base: {
        matched: true,
        path: 'troubleshooting/authentication-sso.md',
        section: 'Troubleshooting: Authentication & SSO > New Users Cannot Authenticate via SSO',
        score: 0.352,
      },
      recommended_team: 'WorkflowEngine Support',
      first_response:
        'We identified the missing endpoint field in your WorkflowEngine SSO configuration affecting new Azure AD users. Please verify the IdP ACS endpoint value and share a redacted configuration snapshot if the error persists.',
    },
  },
  {
    id: 'dataloss',
    label: 'Production data loss alert',
    tag: 'P1 · Review Queue',
    subject: 'Missing records after DataBridge Pro sync job',
    body: 'After running the nightly DataBridge Pro pipeline, 14,200 ledger rows are missing in production reporting. Finance close is blocked until data is restored.',
    fallback: {
      ticket_id: 'LOCAL-D82F1A09C4',
      product: 'DataBridge Pro',
      product_area: 'Pipeline Monitoring',
      category: 'Data Loss',
      urgency: 'P1' as Urgency,
      reasoning:
        'Active production data loss blocking finance close. Deterministic SLA routing escalates directly to Critical Support and queues for human review.',
      known_issue: false,
      knowledge_base: {
        matched: false,
        path: null,
        section: null,
        score: null,
      },
      recommended_team: 'Critical Support',
      first_response:
        'This has been escalated to Critical Support as P1. Please pause any retry jobs against the affected pipeline so we can preserve audit logs and verify snapshot recovery.',
    },
  },
  {
    id: 'feature',
    label: 'Bulk archive request',
    tag: 'P4 · Adversarial',
    subject: 'Request: bulk archive entries in DataBridge Pro Data Ingestion',
    body: 'Currently DataBridge Pro only allows individual archive entries in the Data Ingestion module. As our usage has scaled to 116 users we urgently need bulk operations. Workaround is manual one-by-one.',
    fallback: {
      ticket_id: 'TKT-10000',
      product: 'DataBridge Pro',
      product_area: 'Data Ingestion',
      category: 'Feature Request',
      urgency: 'P4' as Urgency,
      reasoning:
        'Urgent wording ("urgently need") describes a non-breaking feature enhancement with a manual workaround; correctly held at P4.',
      known_issue: false,
      knowledge_base: {
        matched: false,
        path: null,
        section: null,
        score: null,
      },
      recommended_team: 'DataBridge Support',
      first_response:
        'Thank you for sharing this request for bulk archive operations in DataBridge Pro. We logged the enhancement request for your team of 116 users and will share roadmap updates when available.',
    },
  },
];

export const ACCOUNTS = [
  {
    account_id: 'ACC-3336',
    company: 'Omni Consumer Products',
    status: 'At Risk',
    trend: 'Inactive',
    seats: '42 / 120',
    open_tickets: 7,
    nps: 4,
    renewal: '2026-06-25',
    arr: '$180,000',
    fallback: {
      account_id: 'ACC-3336',
      executive_summary:
        'Omni Consumer Products (ACC-3336) is currently in an At Risk state with an Inactive usage trend and 7 open tickets. Recent escalation notes indicate 3 consecutive P1 tickets in the last 30 days and the customer is evaluating competing vendors. Contract renewal is approaching within 90 days, requiring proactive executive intervention.',
      risks: [
        {
          risk_type: 'Operational',
          severity: 'High' as const,
          explanation: 'DataBridge Pro experiencing severe performance degradation in recent ticket history.',
          ticket_id: 'TKT-10293',
          evidence_quote: 'DataBridge Pro running extremely slowly for our team',
        },
        {
          risk_type: 'Churn',
          severity: 'Critical' as const,
          explanation: 'Decision maker evaluating competing vendor combined with inactive usage trend.',
          ticket_id: null,
          evidence_quote: null,
        },
      ],
      talking_points: [
        'Address the recent DataBridge Pro performance degradation in EU-West.',
        'Review customer satisfaction drivers and address competing vendor evaluation.',
        'Align on renewal timeline scheduled within the next 89 days.',
      ],
    },
  },
  {
    account_id: 'ACC-7397',
    company: 'Bluth Company',
    status: 'At Risk',
    trend: 'Declining',
    seats: '68 / 110',
    open_tickets: 6,
    nps: 5,
    renewal: '2026-07-18',
    arr: '$142,000',
    fallback: {
      account_id: 'ACC-7397',
      executive_summary:
        'Bluth Company (ACC-7397) shows elevated open ticket volume alongside recent P1 activity and escalation notes. A recent integration ticket highlights friction between AnalyticsHub and Azure AD. The TAM should review escalation ownership and integration stability prior to renewal.',
      risks: [
        {
          risk_type: 'Operational',
          severity: 'High' as const,
          explanation: 'Recent ticket cites AnalyticsHub + Azure AD integration failure.',
          ticket_id: 'TKT-10047',
          evidence_quote: 'Integration issue: AnalyticsHub + Azure AD',
        },
        {
          risk_type: 'Operational',
          severity: 'High' as const,
          explanation: 'Account record shows elevated open ticket volume, P1 activity, and escalation notes.',
          ticket_id: null,
          evidence_quote: null,
        },
      ],
      talking_points: [
        'Resolve the open AnalyticsHub + Azure AD authentication blocker.',
        'Establish weekly incident checkpoints until open ticket volume drops below 3.',
      ],
    },
  },
  {
    account_id: 'ACC-3033',
    company: 'Polaris Group',
    status: 'Healthy',
    trend: 'Increasing',
    seats: '94 / 100',
    open_tickets: 5,
    nps: 8,
    renewal: '2026-11-12',
    arr: '$96,000',
    fallback: {
      account_id: 'ACC-3033',
      executive_summary:
        'Polaris Group (ACC-3033) shows healthy status and increasing seat usage, with no matching ticket history in the 90-day window. Because no recent tickets matched this exact account_id, DeskMind derives signals strictly from account-level telemetry. The TAM should verify why the account-level open ticket counter reads 5.',
      risks: [
        {
          risk_type: 'Operational',
          severity: 'Medium' as const,
          explanation: 'Account record shows open ticket counter of 5 with no matching 90-day ticket history.',
          ticket_id: null,
          evidence_quote: null,
        },
      ],
      talking_points: [
        'Reconcile account-level open ticket counter against exact account_id ticket records.',
        'Review expansion readiness given 94% licensed seat utilization.',
      ],
    },
  },
  {
    account_id: 'ACC-5748',
    company: 'Cyberdyne Systems',
    status: 'At Risk',
    trend: 'Declining',
    seats: '128 / 210',
    open_tickets: 8,
    nps: 4,
    renewal: '2026-08-03',
    arr: '$224,000',
    fallback: {
      account_id: 'ACC-5748',
      executive_summary:
        'Cyberdyne Systems (ACC-5748) exhibits elevated open ticket volume and declining adoption. Exact account_id matching surfaces a recent SecureVault Key Management latency ticket despite noisy metadata. Proactive performance engineering follow-up is recommended before the Q3 renewal.',
      risks: [
        {
          risk_type: 'Operational',
          severity: 'High' as const,
          explanation: 'Severe Key Management dashboard latency reported in SecureVault.',
          ticket_id: 'TKT-10197',
          evidence_quote: 'Our Key Management dashboard in SecureVault is now taking over 76 seconds to load.',
        },
      ],
      talking_points: [
        'Share root-cause update for the 76-second SecureVault Key Management load times.',
        'Audit remaining open tickets to ensure no cross-account misattribution.',
      ],
    },
  },
];

export const GRAPH_FALLBACK: Record<string, GraphResponse> = {
  CloudSync: {
    product: 'CloudSync',
    affected_accounts: ['ACC-1042', 'ACC-1785', 'ACC-2204', 'ACC-3336', 'ACC-4190', 'ACC-5748', 'ACC-6812', 'ACC-7397'],
    kb_sections: [
      { path: 'products/cloudsync.md', section: 'Core Modules > Bandwidth Limits' },
      { path: 'products/cloudsync.md', section: 'Core Modules > Permissions' },
      { path: 'products/cloudsync.md', section: 'Core Modules > Webhook Delivery' },
      { path: 'troubleshooting/performance-and-integrations.md', section: 'Snowflake Integration: Common Issues' },
    ],
  },
  WorkflowEngine: {
    product: 'WorkflowEngine',
    affected_accounts: ['ACC-1120', 'ACC-2841', 'ACC-3902', 'ACC-5114', 'ACC-6409'],
    kb_sections: [
      { path: 'products/workflowengine.md', section: 'Common Support Scenarios > Duplicate workflow executions' },
      { path: 'troubleshooting/authentication-sso.md', section: 'New Users Cannot Authenticate via SSO' },
    ],
  },
  'DataBridge Pro': {
    product: 'DataBridge Pro',
    affected_accounts: ['ACC-1408', 'ACC-3336', 'ACC-4821', 'ACC-7050', 'ACC-8912'],
    kb_sections: [
      { path: 'products/databridge-pro.md', section: 'Data Ingestion > Pipeline Monitoring' },
      { path: 'products/databridge-pro.md', section: 'Troubleshooting > Connection Timeouts' },
    ],
  },
  SecureVault: {
    product: 'SecureVault',
    affected_accounts: ['ACC-2091', 'ACC-5748', 'ACC-6305'],
    kb_sections: [
      { path: 'products/securevault.md', section: 'Key Management > Performance' },
      { path: 'billing/billing-and-plans.md', section: 'How Seat Billing Works' },
    ],
  },
  AnalyticsHub: {
    product: 'AnalyticsHub',
    affected_accounts: ['ACC-1892', 'ACC-3617', 'ACC-7397', 'ACC-8041'],
    kb_sections: [
      { path: 'products/analyticshub.md', section: 'Dashboard loads slowly or times out' },
      { path: 'troubleshooting/authentication-sso.md', section: 'SAML Group Mapping' },
    ],
  },
};

export const RETRIEVAL_BENCHMARK = [
  { method: 'TF-IDF (kept)', recall3: 0.7016, mrr3: 0.5403, kept: true },
  { method: 'Hybrid (50/50)', recall3: 0.6935, mrr3: 0.5511, kept: false },
  { method: 'Embeddings (e5-small)', recall3: 0.6452, mrr3: 0.414, kept: false },
];

export const LIVE_BASELINE = {
  overall: 0.784,
  task1: 0.7278,
  task2: 0.8403,
  passed: 3,
  total: 12,
  coverage: 80.77,
  tests: 100,
  goldenTotal: 120,
  goldenReviewed: 0,
  judgeSamples: 0,
  offlineGate: 0.9833,
};

export const PRODUCTS = ['CloudSync', 'WorkflowEngine', 'DataBridge Pro', 'SecureVault', 'AnalyticsHub'];

export async function checkApiHealth(): Promise<boolean> {
  try {
    const res = await fetch('/api/health', { signal: AbortSignal.timeout(1800) });
    return res.ok;
  } catch {
    return false;
  }
}

export async function runTriageApi(
  subject: string,
  body: string,
  demo: boolean
): Promise<{ data: TriageResponse; live: boolean }> {
  try {
    const res = await fetch(`/api/triage?demo=${demo ? 'true' : 'false'}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ subject, body }),
      signal: AbortSignal.timeout(30000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return { data: (await res.json()) as TriageResponse, live: true };
  } catch {
    const matched = SAMPLE_TICKETS.find((t) => t.subject === subject) ?? SAMPLE_TICKETS[0];
    return { data: matched.fallback, live: false };
  }
}

export async function runAccountHealthApi(
  accountId: string,
  demo: boolean
): Promise<{ data: AccountHealthResponse; live: boolean }> {
  try {
    const res = await fetch(`/api/account-health/${encodeURIComponent(accountId)}?demo=${demo ? 'true' : 'false'}`, {
      signal: AbortSignal.timeout(30000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return { data: (await res.json()) as AccountHealthResponse, live: true };
  } catch {
    const acc = ACCOUNTS.find((a) => a.account_id === accountId) ?? ACCOUNTS[0];
    return { data: acc.fallback, live: false };
  }
}

export async function runGraphApi(product: string): Promise<{ data: GraphResponse; live: boolean }> {
  try {
    const res = await fetch(`/api/graph/product/${encodeURIComponent(product)}`, {
      signal: AbortSignal.timeout(4000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return { data: (await res.json()) as GraphResponse, live: true };
  } catch {
    return { data: GRAPH_FALLBACK[product] ?? GRAPH_FALLBACK.CloudSync, live: false };
  }
}
