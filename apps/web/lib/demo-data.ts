import type { ModuleId } from "./modules";
import type { OperationalStatus } from "./statuses";

export interface TelemetryBandItem {
  id: string;
  label: string;
  moduleId: ModuleId;
  headline: string;
  subline: string;
  status: OperationalStatus;
  segments?: readonly { label: string; pct: number; colorVar: string }[];
  ratioPct?: number;
}

export interface DemoProjectRecord {
  id: string;
  code: string;
  title: string;
  client: string;
  stage: "Brief" | "Design" | "Fabrication" | "QA" | "Handover";
  stageIndex: number;
  status: OperationalStatus;
  progress: number;
  targetWindow: string;
  owner: string;
  deliverables: readonly string[];
}

export interface DemoExceptionItem {
  id: string;
  code: string;
  title: string;
  moduleId: ModuleId;
  status: OperationalStatus;
  severityLabel: string;
  owner: string;
  targetHref: string;
  summary: string;
  requiredDecision: string;
}

export interface DemoDeadlineItem {
  id: string;
  code: string;
  windowLabel: string;
  title: string;
  moduleId: ModuleId;
  status: OperationalStatus;
  targetHref: string;
}

export interface DemoActivityRecord {
  id: string;
  code: string;
  timestamp: string;
  moduleId: ModuleId;
  title: string;
  description: string;
  actor: string;
  status: OperationalStatus;
  targetHref: string;
}

export interface DemoPipelineStage {
  id: string;
  stage: string;
  countLabel: string;
  sharePct: number;
  status: OperationalStatus;
}

export interface DemoAgingBucket {
  id: string;
  bucket: string;
  amountLabel: string;
  sharePct: number;
  status: OperationalStatus;
}

/* Phase 3 Module Demo Datasets */

export interface DemoCrmRecord {
  id: string;
  code: string;
  accountName: string;
  contactName: string;
  contactRole: string;
  recordType: "Enquiry" | "Account";
  sector: string;
  status: OperationalStatus;
  lastTouch: string;
  briefSummary: string;
  channel: string;
}

export interface DemoQuotationRecord {
  id: string;
  code: string;
  revision: string;
  client: string;
  scopeTitle: string;
  stage: "Enquiry Intake" | "Drafting" | "Client Review" | "Approved" | "Rejected";
  amountDisplay: string;
  marginDisplay: string;
  validityWindow: string;
  status: OperationalStatus;
  lineItems: readonly { item: string; spec: string; qty: string }[];
}

export interface DemoInvoiceRecord {
  id: string;
  code: string;
  account: string;
  projectRef: string;
  issueDate: string;
  dueDate: string;
  agingBucket: "Current" | "1-30d" | "31-60d" | "60+d";
  amountDisplay: string;
  balanceDisplay: string;
  status: OperationalStatus;
  scheduleBreakdown: readonly { milestone: string; due: string; allocation: string }[];
}

/* Phase 4 Remaining Module Demo Datasets */

export interface DemoProcurementRecord {
  id: string;
  code: string;
  vendor: string;
  category: string;
  projectRef: string;
  leadTime: string;
  amountDisplay: string;
  status: OperationalStatus;
}

export interface DemoWorkforceRecord {
  id: string;
  code: string;
  unitName: string;
  lead: string;
  activeShift: string;
  allocationPct: number;
  headcountDisplay: string;
  status: OperationalStatus;
}

export interface DemoTenderRecord {
  id: string;
  code: string;
  authority: string;
  title: string;
  submissionWindow: string;
  compliancePct: number;
  status: OperationalStatus;
  checklistSummary: readonly string[];
}

export interface DemoDocumentRecord {
  id: string;
  code: string;
  folder: "Technical Drawings" | "Contracts" | "Tender Dossiers" | "SOPs";
  title: string;
  revision: string;
  ownerModule: ModuleId;
  updatedLabel: string;
  status: OperationalStatus;
}

export interface DemoAutomationRecord {
  id: string;
  code: string;
  triggerName: string;
  sourceModule: ModuleId;
  cadence: string;
  lastRunLabel: string;
  status: OperationalStatus;
  ruleSummary: string;
}

export const DEMO_TELEMETRY_BAND: readonly TelemetryBandItem[] = [
  {
    id: "health",
    label: "Business Health (Demo)",
    moduleId: "command-centre",
    headline: "NOMINAL",
    subline: "4 / 4 shell subsystems staged · No live telemetry connected",
    status: "success",
    ratioPct: 100,
  },
  {
    id: "execution",
    label: "Active Execution (Demo)",
    moduleId: "projects",
    headline: "04 Slots",
    subline: "Sample production load · Connect Projects service",
    status: "in-progress",
    ratioPct: 68,
  },
  {
    id: "pipeline",
    label: "Commercial Pipeline (Demo)",
    moduleId: "commercial",
    headline: "04 Quotes",
    subline: "Sample stage distribution · Connect Commercial engine",
    status: "pending",
    segments: [
      { label: "Enquiry", pct: 25, colorVar: "#3B82F6" },
      { label: "Draft", pct: 30, colorVar: "#94A3B8" },
      { label: "Review", pct: 25, colorVar: "#F59E0B" },
      { label: "Approved", pct: 20, colorVar: "#16A34A" },
    ],
  },
  {
    id: "cash-ar",
    label: "Cash & Receivables (Demo)",
    moduleId: "finance",
    headline: "-- Exposure",
    subline: "Sample aging split · Connect Finance ledger",
    status: "overdue",
    segments: [
      { label: "Current", pct: 48, colorVar: "#10B981" },
      { label: "1-30d", pct: 24, colorVar: "#3B82F6" },
      { label: "31-60d", pct: 16, colorVar: "#F59E0B" },
      { label: "60+d", pct: 12, colorVar: "#EF4444" },
    ],
  },
];

export const DEMO_ACTIVE_PROJECTS: readonly DemoProjectRecord[] = [
  {
    id: "prj-001",
    code: "DEMO-PRJ-001",
    title: "Sample Architectural Signage Rollout",
    client: "Demo Enterprise Account A",
    stage: "Fabrication",
    stageIndex: 3,
    status: "in-progress",
    progress: 68,
    targetWindow: "Demo Window · Wk 03",
    owner: "Production Unit (Demo)",
    deliverables: [
      "Site measurement sign-off (Demo complete)",
      "CNC & acrylic fabrication batch (Demo active)",
      "On-site installation & QA handover (Pending)",
    ],
  },
  {
    id: "prj-002",
    code: "DEMO-PRJ-002",
    title: "Sample Corporate Wayfinding Package",
    client: "Demo Civic Authority B",
    stage: "QA",
    stageIndex: 4,
    status: "approved",
    progress: 90,
    targetWindow: "Demo Window · Wk 01",
    owner: "Design & Print (Demo)",
    deliverables: [
      "Final print proofs approved (Demo complete)",
      "Finishing & lamination QC check (Demo active)",
      "Dispatch manifest confirmation (Pending)",
    ],
  },
  {
    id: "prj-003",
    code: "DEMO-PRJ-003",
    title: "Sample Exhibition Pavilion Structure",
    client: "Demo Trade Group C",
    stage: "Design",
    stageIndex: 2,
    status: "on-hold",
    progress: 40,
    targetWindow: "Demo Window · TBD",
    owner: "Fabrication Lead (Demo)",
    deliverables: [
      "Structural elevation drawings (Demo complete)",
      "Client material finish revision (On Hold)",
      "Vendor aluminum extrusion PO (Blocked)",
    ],
  },
  {
    id: "prj-004",
    code: "DEMO-PRJ-004",
    title: "Sample Retail Facade Rebrand Kit",
    client: "Demo Retail Chain D",
    stage: "Brief",
    stageIndex: 1,
    status: "pending",
    progress: 22,
    targetWindow: "Demo Window · Wk 05",
    owner: "Account Ops (Demo)",
    deliverables: [
      "Store survey brief intake (Demo active)",
      "Commercial BOQ alignment (Pending)",
    ],
  },
];

export const DEMO_PIPELINE_STAGES: readonly DemoPipelineStage[] = [
  { id: "st-enq", stage: "Enquiry Intake", countLabel: "Demo Slot", sharePct: 82, status: "in-progress" },
  { id: "st-drf", stage: "Drafting Quote", countLabel: "Demo Slot", sharePct: 60, status: "draft" },
  { id: "st-rev", stage: "Client Review", countLabel: "Demo Slot", sharePct: 44, status: "pending" },
  { id: "st-apr", stage: "Approved", countLabel: "Demo Slot", sharePct: 28, status: "approved" },
];

export const DEMO_AGING_BUCKETS: readonly DemoAgingBucket[] = [
  { id: "ag-cur", bucket: "Current", amountLabel: "Demo --", sharePct: 48, status: "success" },
  { id: "ag-30", bucket: "1–30 Days", amountLabel: "Demo --", sharePct: 24, status: "in-progress" },
  { id: "ag-60", bucket: "31–60 Days", amountLabel: "Demo --", sharePct: 16, status: "pending" },
  { id: "ag-90", bucket: "60+ Overdue", amountLabel: "Demo --", sharePct: 12, status: "overdue" },
];

export const DEMO_EXCEPTIONS_AND_DECISIONS: readonly DemoExceptionItem[] = [
  {
    id: "exc-01",
    code: "DEMO-TND-04",
    title: "Sample Tender Compliance Window Alert",
    moduleId: "government-tenders",
    status: "critical",
    severityLabel: "Critical Priority",
    owner: "Bid Desk (Demo)",
    targetHref: "/tenders",
    summary:
      "Demonstration alert illustrating how urgent public tender compliance gates surface on the Command Centre.",
    requiredDecision: "Verify sample annexure checklist & security deposit slot.",
  },
  {
    id: "exc-02",
    code: "DEMO-INV-003",
    title: "Sample Aged Receivable Follow-Up",
    moduleId: "finance",
    status: "overdue",
    severityLabel: "Overdue Slot",
    owner: "Accounts Desk (Demo)",
    targetHref: "/finance",
    summary:
      "Demonstration entry showing how overdue receivable slots are escalated for executive visibility.",
    requiredDecision: "Confirm sample client statement dispatch.",
  },
  {
    id: "exc-03",
    code: "DEMO-PO-019",
    title: "Sample Material Requisition Sign-Off",
    moduleId: "procurement",
    status: "pending",
    severityLabel: "Pending Approval",
    owner: "Procurement (Demo)",
    targetHref: "/procurement",
    summary:
      "Demonstration purchase approval item awaiting threshold sign-off prior to vendor release.",
    requiredDecision: "Approve sample aluminum composite sheet requisition.",
  },
  {
    id: "exc-04",
    code: "DEMO-QUO-012",
    title: "Sample Commercial Margin Review",
    moduleId: "commercial",
    status: "draft",
    severityLabel: "Decision Slot",
    owner: "Commercial (Demo)",
    targetHref: "/commercial",
    summary:
      "Demonstration quotation awaiting commercial terms verification before client issue.",
    requiredDecision: "Review sample BOQ discount threshold.",
  },
];

export const DEMO_UPCOMING_DEADLINES: readonly DemoDeadlineItem[] = [
  {
    id: "dl-01",
    code: "DEMO-TND-04",
    windowLabel: "T-01d (Demo)",
    title: "Sample Municipal Tender Dossier Cutoff",
    moduleId: "government-tenders",
    status: "critical",
    targetHref: "/tenders",
  },
  {
    id: "dl-02",
    code: "DEMO-PRJ-002",
    windowLabel: "T-03d (Demo)",
    title: "Sample Wayfinding QA Inspection",
    moduleId: "projects",
    status: "approved",
    targetHref: "/projects",
  },
  {
    id: "dl-03",
    code: "DEMO-QUO-011",
    windowLabel: "T-05d (Demo)",
    title: "Sample Quote Validity Expiry",
    moduleId: "commercial",
    status: "pending",
    targetHref: "/commercial",
  },
  {
    id: "dl-04",
    code: "DEMO-INV-002",
    windowLabel: "T-07d (Demo)",
    title: "Sample Milestone Invoice Due Date",
    moduleId: "finance",
    status: "in-progress",
    targetHref: "/finance",
  },
];

export const DEMO_AUDIT_ACTIVITIES: readonly DemoActivityRecord[] = [
  {
    id: "act-01",
    code: "DEMO-TND-04",
    timestamp: "Demo · 16:45",
    moduleId: "government-tenders",
    title: "Sample tender compliance threshold flagged",
    description:
      "Demonstration audit entry showing critical tender compliance tracking.",
    actor: "System Preview",
    status: "critical",
    targetHref: "/tenders",
  },
  {
    id: "act-02",
    code: "DEMO-PO-019",
    timestamp: "Demo · 14:00",
    moduleId: "procurement",
    title: "Sample vendor requisition staged for review",
    description:
      "Demonstration audit entry illustrating material purchase requisition logging.",
    actor: "Demo Operator",
    status: "pending",
    targetHref: "/procurement",
  },
  {
    id: "act-03",
    code: "DEMO-CRM-008",
    timestamp: "Demo · 11:15",
    moduleId: "crm",
    title: "Sample client enquiry logged into intake queue",
    description:
      "Demonstration audit entry representing inbound client brief registration.",
    actor: "Demo Operator",
    status: "in-progress",
    targetHref: "/crm",
  },
  {
    id: "act-04",
    code: "DEMO-QUO-010",
    timestamp: "Demo · 09:30",
    moduleId: "commercial",
    title: "Sample quotation revision approved",
    description:
      "Demonstration audit entry showing commercial proposal sign-off logging.",
    actor: "Demo Operator",
    status: "approved",
    targetHref: "/commercial",
  },
  {
    id: "act-05",
    code: "DEMO-PRJ-001",
    timestamp: "Demo · 08:50",
    moduleId: "projects",
    title: "Sample fabrication milestone updated",
    description:
      "Demonstration audit entry tracking workshop production stage progress.",
    actor: "Workshop Lead (Demo)",
    status: "success",
    targetHref: "/projects",
  },
];

export const DEMO_CRM_RECORDS: readonly DemoCrmRecord[] = [
  {
    id: "crm-01",
    code: "DEMO-CRM-008",
    accountName: "Demo Enterprise Account A",
    contactName: "Sample Contact · Operations",
    contactRole: "Facilities Lead (Demo)",
    recordType: "Enquiry",
    sector: "Commercial Real Estate",
    status: "in-progress",
    lastTouch: "Demo · Today",
    briefSummary:
      "Demonstration inbound enquiry for multi-floor architectural signage & lobby branding scope.",
    channel: "Direct Brief (Demo)",
  },
  {
    id: "crm-02",
    code: "DEMO-CRM-009",
    accountName: "Demo Civic Authority B",
    contactName: "Sample Contact · Procurement",
    contactRole: "Project Officer (Demo)",
    recordType: "Account",
    sector: "Public Infrastructure",
    status: "approved",
    lastTouch: "Demo · -2d",
    briefSummary:
      "Demonstration active public-sector account with ongoing wayfinding delivery.",
    channel: "Tender Registry (Demo)",
  },
  {
    id: "crm-03",
    code: "DEMO-CRM-010",
    accountName: "Demo Trade Group C",
    contactName: "Sample Contact · Events",
    contactRole: "Exhibitions Manager (Demo)",
    recordType: "Account",
    sector: "Exhibitions & Pavilions",
    status: "on-hold",
    lastTouch: "Demo · -5d",
    briefSummary:
      "Demonstration account paused pending revised exhibition booth specification.",
    channel: "Account Referral (Demo)",
  },
  {
    id: "crm-04",
    code: "DEMO-CRM-011",
    accountName: "Demo Retail Chain D",
    contactName: "Sample Contact · Expansion",
    contactRole: "Rollout Coordinator (Demo)",
    recordType: "Enquiry",
    sector: "Retail",
    status: "pending",
    lastTouch: "Demo · -1d",
    briefSummary:
      "Demonstration new enquiry for store-front illuminated fascia rollout survey.",
    channel: "Web Intake (Demo)",
  },
];

export const DEMO_QUOTATIONS: readonly DemoQuotationRecord[] = [
  {
    id: "quo-01",
    code: "DEMO-QUO-010",
    revision: "REV-02",
    client: "Demo Enterprise Account A",
    scopeTitle: "Sample Architectural Signage BOQ",
    stage: "Approved",
    amountDisplay: "Demo --",
    marginDisplay: "--%",
    validityWindow: "Demo · 30d",
    status: "approved",
    lineItems: [
      { item: "Brushed Brass Lobby Letters", spec: "CNC 8mm + concealed pins", qty: "Demo qty" },
      { item: "Directional Wayfinding Totems", spec: "Powder-coated aluminum", qty: "Demo qty" },
    ],
  },
  {
    id: "quo-02",
    code: "DEMO-QUO-011",
    revision: "REV-01",
    client: "Demo Retail Chain D",
    scopeTitle: "Sample Storefront Fascia Package",
    stage: "Client Review",
    amountDisplay: "Demo --",
    marginDisplay: "--%",
    validityWindow: "Demo · 14d",
    status: "pending",
    lineItems: [
      { item: "Illuminated Acrylic Fascia", spec: "LED backlit channel", qty: "Demo qty" },
      { item: "Site Survey & Installation", spec: "Regional crew slot", qty: "Demo qty" },
    ],
  },
  {
    id: "quo-03",
    code: "DEMO-QUO-012",
    revision: "REV-01",
    client: "Demo Trade Group C",
    scopeTitle: "Sample Pavilion Fabrication Estimate",
    stage: "Drafting",
    amountDisplay: "Demo --",
    marginDisplay: "--%",
    validityWindow: "Demo · Draft",
    status: "draft",
    lineItems: [
      { item: "Modular Truss Framing", spec: "Anodized extrusion spec", qty: "Demo qty" },
      { item: "Large-Format Tension Graphics", spec: "Fire-retardant textile", qty: "Demo qty" },
    ],
  },
  {
    id: "quo-04",
    code: "DEMO-QUO-013",
    revision: "REV-01",
    client: "Demo Hospitality Group E",
    scopeTitle: "Sample Exterior Monolith Proposal",
    stage: "Rejected",
    amountDisplay: "Demo --",
    marginDisplay: "--%",
    validityWindow: "Demo · Closed",
    status: "rejected",
    lineItems: [
      { item: "3.2m Illuminated Pylon", spec: "Galvanized steel core", qty: "Demo qty" },
    ],
  },
];

export const DEMO_INVOICES: readonly DemoInvoiceRecord[] = [
  {
    id: "inv-01",
    code: "DEMO-INV-001",
    account: "Demo Civic Authority B",
    projectRef: "DEMO-PRJ-002",
    issueDate: "Demo · Day 01",
    dueDate: "Demo · Day 30",
    agingBucket: "Current",
    amountDisplay: "Demo --",
    balanceDisplay: "Demo --",
    status: "success",
    scheduleBreakdown: [
      { milestone: "Advance Mobilization (Demo)", due: "Settled", allocation: "40%" },
      { milestone: "Pre-Dispatch QA (Demo)", due: "Current", allocation: "60%" },
    ],
  },
  {
    id: "inv-02",
    code: "DEMO-INV-002",
    account: "Demo Enterprise Account A",
    projectRef: "DEMO-PRJ-001",
    issueDate: "Demo · -18d",
    dueDate: "Demo · +12d",
    agingBucket: "1-30d",
    amountDisplay: "Demo --",
    balanceDisplay: "Demo --",
    status: "in-progress",
    scheduleBreakdown: [
      { milestone: "Fabrication Stage Billing (Demo)", due: "1-30d window", allocation: "50%" },
    ],
  },
  {
    id: "inv-03",
    code: "DEMO-INV-003",
    account: "Demo Trade Group C",
    projectRef: "DEMO-PRJ-003",
    issueDate: "Demo · -72d",
    dueDate: "Demo · -42d",
    agingBucket: "60+d",
    amountDisplay: "Demo --",
    balanceDisplay: "Demo --",
    status: "overdue",
    scheduleBreakdown: [
      { milestone: "Design Phase Retainer (Demo)", due: "Overdue slot", allocation: "100%" },
    ],
  },
  {
    id: "inv-04",
    code: "DEMO-INV-004",
    account: "Demo Retail Chain D",
    projectRef: "DEMO-PRJ-004",
    issueDate: "Demo · -40d",
    dueDate: "Demo · -10d",
    agingBucket: "31-60d",
    amountDisplay: "Demo --",
    balanceDisplay: "Demo --",
    status: "pending",
    scheduleBreakdown: [
      { milestone: "Site Survey Assessment (Demo)", due: "31-60d window", allocation: "100%" },
    ],
  },
];

export const DEMO_PROCUREMENT_RECORDS: readonly DemoProcurementRecord[] = [
  {
    id: "po-01",
    code: "DEMO-PO-019",
    vendor: "Demo Metals & Composites Co.",
    category: "Aluminum Composite Panels",
    projectRef: "DEMO-PRJ-001",
    leadTime: "Demo · 4d",
    amountDisplay: "Demo --",
    status: "pending",
  },
  {
    id: "po-02",
    code: "DEMO-PO-018",
    vendor: "Demo LED Systems Ltd.",
    category: "IP67 Backlit Modules",
    projectRef: "DEMO-PRJ-004",
    leadTime: "Demo · 6d",
    amountDisplay: "Demo --",
    status: "approved",
  },
  {
    id: "po-03",
    code: "DEMO-PO-017",
    vendor: "Demo Print Substrates Inc.",
    category: "Cast Vinyl & Laminate",
    projectRef: "DEMO-PRJ-002",
    leadTime: "Delivered (Demo)",
    amountDisplay: "Demo --",
    status: "success",
  },
];

export const DEMO_WORKFORCE_RECORDS: readonly DemoWorkforceRecord[] = [
  {
    id: "wf-01",
    code: "UNIT-FAB",
    unitName: "CNC & Metal Fabrication (Demo)",
    lead: "Workshop Lead (Demo)",
    activeShift: "Day Shift · 08:00–17:00",
    allocationPct: 82,
    headcountDisplay: "-- Staff",
    status: "in-progress",
  },
  {
    id: "wf-02",
    code: "UNIT-PRT",
    unitName: "Large-Format Print & Finishing (Demo)",
    lead: "Print Supervisor (Demo)",
    activeShift: "Day Shift · 08:00–17:00",
    allocationPct: 64,
    headcountDisplay: "-- Staff",
    status: "success",
  },
  {
    id: "wf-03",
    code: "UNIT-INS",
    unitName: "Field Installation Crews (Demo)",
    lead: "Site Coordinator (Demo)",
    activeShift: "Field Dispatch",
    allocationPct: 90,
    headcountDisplay: "-- Crews",
    status: "pending",
  },
];

export const DEMO_TENDER_RECORDS: readonly DemoTenderRecord[] = [
  {
    id: "tnd-01",
    code: "DEMO-TND-04",
    authority: "Demo Municipal Works Dept.",
    title: "Sample Civic Wayfinding & Signage Framework",
    submissionWindow: "T-01d (Demo)",
    compliancePct: 75,
    status: "critical",
    checklistSummary: [
      "Technical specification schedule (Staged)",
      "EMD / Security instrument verification (Critical)",
      "ISO & workshop capability dossier (Verified)",
    ],
  },
  {
    id: "tnd-02",
    code: "DEMO-TND-05",
    authority: "Demo Transit Authority",
    title: "Sample Station Environmental Graphics Package",
    submissionWindow: "T-12d (Demo)",
    compliancePct: 45,
    status: "in-progress",
    checklistSummary: [
      "Pre-bid clarification queries (Drafting)",
      "BOQ unit rate build-up (In Progress)",
    ],
  },
  {
    id: "tnd-03",
    code: "DEMO-TND-03",
    authority: "Demo Civic Authority B",
    title: "Sample Public Park Interpretive Signage",
    submissionWindow: "Closed (Demo)",
    compliancePct: 100,
    status: "approved",
    checklistSummary: ["Awarded and transitioned to DEMO-PRJ-002"],
  },
];

export const DEMO_DOCUMENT_RECORDS: readonly DemoDocumentRecord[] = [
  {
    id: "doc-01",
    code: "DOC-CAD-104",
    folder: "Technical Drawings",
    title: "Sample Lobby Brass Lettering Elevation Spec (Demo)",
    revision: "v2.1",
    ownerModule: "projects",
    updatedLabel: "Demo · Today",
    status: "approved",
  },
  {
    id: "doc-02",
    code: "DOC-CNT-028",
    folder: "Contracts",
    title: "Sample Master Fabrication Agreement Template (Demo)",
    revision: "v1.4",
    ownerModule: "commercial",
    updatedLabel: "Demo · -3d",
    status: "draft",
  },
  {
    id: "doc-03",
    code: "DOC-TND-019",
    folder: "Tender Dossiers",
    title: "Sample Municipal Bid Compliance Matrix (Demo)",
    revision: "v3.0",
    ownerModule: "government-tenders",
    updatedLabel: "Demo · Today",
    status: "pending",
  },
  {
    id: "doc-04",
    code: "DOC-SOP-007",
    folder: "SOPs",
    title: "Sample Pre-Dispatch Quality Gate Checklist (Demo)",
    revision: "v1.0",
    ownerModule: "administration",
    updatedLabel: "Demo · -14d",
    status: "success",
  },
];

export const DEMO_AUTOMATION_RECORDS: readonly DemoAutomationRecord[] = [
  {
    id: "aut-01",
    code: "RULE-TND-01",
    triggerName: "Tender Deadline Escalation Monitor (Demo)",
    sourceModule: "government-tenders",
    cadence: "Scheduled Check (Pending)",
    lastRunLabel: "Not Active",
    status: "draft",
    ruleSummary:
      "Flags tender submissions within 48h of cutoff if compliance checklist < 100%.",
  },
  {
    id: "aut-02",
    code: "RULE-FIN-02",
    triggerName: "Receivables Aging Threshold Alert (Demo)",
    sourceModule: "finance",
    cadence: "Daily Ledger Sweep (Pending)",
    lastRunLabel: "Not Active",
    status: "draft",
    ruleSummary:
      "Escalates overdue invoices crossing 30d / 60d buckets to Command Centre exceptions.",
  },
  {
    id: "aut-03",
    code: "RULE-CRM-03",
    triggerName: "Enquiry Brief Structured Intake (Demo)",
    sourceModule: "crm",
    cadence: "Event Trigger (Pending)",
    lastRunLabel: "Not Active",
    status: "draft",
    ruleSummary:
      "Extracts dimensions, substrate requirements, and target dates from inbound briefs.",
  },
];
