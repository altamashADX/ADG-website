"""Centralised baseline seed catalogue for ADX OS v0.3."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class OrganisationSeed:
    code: str
    name: str
    slug: str
    settings: dict[str, Any]


@dataclass(frozen=True, slots=True)
class DepartmentSeed:
    code: str
    name: str


@dataclass(frozen=True, slots=True)
class RoleSeed:
    code: str
    name: str
    description: str
    is_system: bool = True


@dataclass(frozen=True, slots=True)
class PermissionSeed:
    code: str
    module: str
    resource: str
    action: str
    description: str


INITIAL_ORGANISATION = OrganisationSeed(
    code="ADG",
    name="AD Graphics & Company",
    slug="adg",
    settings={"ecosystem": "ADXverse", "timezone": "Asia/Kolkata"},
)

BASELINE_DEPARTMENTS: tuple[DepartmentSeed, ...] = (
    DepartmentSeed(code="SALES", name="Sales"),
    DepartmentSeed(code="DESIGN", name="Design & Engineering"),
    DepartmentSeed(code="EST", name="Estimation"),
    DepartmentSeed(code="ACC", name="Accounts"),
    DepartmentSeed(code="PROC", name="Procurement"),
    DepartmentSeed(code="FAB", name="Fabrication"),
    DepartmentSeed(code="PROJ", name="Installation & Projects"),
    DepartmentSeed(code="ADMIN", name="Administration"),
)

BASELINE_ROLES: tuple[RoleSeed, ...] = (
    RoleSeed(
        code="OWNER_DIRECTOR",
        name="Owner / Director",
        description="Executive leadership with full governance, approval, and oversight authority.",
    ),
    RoleSeed(
        code="OPERATIONS_MANAGER",
        name="Operations Manager",
        description="Cross-departmental operations coordination across projects, fabrication, and procurement.",
    ),
    RoleSeed(
        code="SALES_EXECUTIVE",
        name="Sales Executive",
        description="Client relationship management, enquiry intake, and commercial coordination.",
    ),
    RoleSeed(
        code="ESTIMATION_TEAM",
        name="Estimation Team",
        description="BOQ preparation, costing, and quotation drafting.",
    ),
    RoleSeed(
        code="ACCOUNTS",
        name="Accounts",
        description="Invoicing, receivables tracking, payables, and financial reconciliation.",
    ),
    RoleSeed(
        code="SITE_SUPERVISOR",
        name="Site Supervisor",
        description="On-site survey, installation supervision, and project handover verification.",
    ),
    RoleSeed(
        code="FABRICATION_TEAM",
        name="Fabrication Team",
        description="Workshop production, print finishing, and fabrication execution.",
    ),
)

GLOBAL_PERMISSIONS: tuple[PermissionSeed, ...] = (
    # command_centre (2)
    PermissionSeed(
        code="command_centre.overview.read",
        module="command_centre",
        resource="overview",
        action="read",
        description="View executive Command Centre operational overview.",
    ),
    PermissionSeed(
        code="command_centre.exceptions.read",
        module="command_centre",
        resource="exceptions",
        action="read",
        description="View cross-module operational exceptions and pending decision alerts.",
    ),
    # crm (6)
    PermissionSeed(
        code="crm.client.read",
        module="crm",
        resource="client",
        action="read",
        description="View client accounts and stakeholder directories.",
    ),
    PermissionSeed(
        code="crm.client.create",
        module="crm",
        resource="client",
        action="create",
        description="Create new client account records.",
    ),
    PermissionSeed(
        code="crm.client.update",
        module="crm",
        resource="client",
        action="update",
        description="Update client account profiles and contacts.",
    ),
    PermissionSeed(
        code="crm.enquiry.read",
        module="crm",
        resource="enquiry",
        action="read",
        description="View inbound client enquiries and briefs.",
    ),
    PermissionSeed(
        code="crm.enquiry.create",
        module="crm",
        resource="enquiry",
        action="create",
        description="Log new inbound client enquiries.",
    ),
    PermissionSeed(
        code="crm.enquiry.update",
        module="crm",
        resource="enquiry",
        action="update",
        description="Update client enquiry status and qualification details.",
    ),
    # commercial (5)
    PermissionSeed(
        code="commercial.quotation.read",
        module="commercial",
        resource="quotation",
        action="read",
        description="View commercial quotations, BOQs, and revisions.",
    ),
    PermissionSeed(
        code="commercial.quotation.create",
        module="commercial",
        resource="quotation",
        action="create",
        description="Draft new commercial quotations.",
    ),
    PermissionSeed(
        code="commercial.quotation.update",
        module="commercial",
        resource="quotation",
        action="update",
        description="Revise quotation pricing and scope lines.",
    ),
    PermissionSeed(
        code="commercial.quotation.approve",
        module="commercial",
        resource="quotation",
        action="approve",
        description="Approve commercial quotations prior to client release.",
    ),
    PermissionSeed(
        code="commercial.quotation.export",
        module="commercial",
        resource="quotation",
        action="export",
        description="Export approved quotations and BOQ schedules.",
    ),
    # projects (4)
    PermissionSeed(
        code="projects.job.read",
        module="projects",
        resource="job",
        action="read",
        description="View project schedules, stage gates, and production jobs.",
    ),
    PermissionSeed(
        code="projects.job.create",
        module="projects",
        resource="job",
        action="create",
        description="Create new project execution jobs.",
    ),
    PermissionSeed(
        code="projects.job.update",
        module="projects",
        resource="job",
        action="update",
        description="Update job progress, deliverables, and assignments.",
    ),
    PermissionSeed(
        code="projects.stage_gate.approve",
        module="projects",
        resource="stage_gate",
        action="approve",
        description="Approve production stage-gate transitions and QA sign-offs.",
    ),
    # procurement (3)
    PermissionSeed(
        code="procurement.requisition.read",
        module="procurement",
        resource="requisition",
        action="read",
        description="View material requisitions and supplier purchase orders.",
    ),
    PermissionSeed(
        code="procurement.requisition.create",
        module="procurement",
        resource="requisition",
        action="create",
        description="Raise material requisitions for project execution.",
    ),
    PermissionSeed(
        code="procurement.purchase_order.approve",
        module="procurement",
        resource="purchase_order",
        action="approve",
        description="Approve vendor purchase orders for release.",
    ),
    # workforce (2)
    PermissionSeed(
        code="workforce.roster.read",
        module="workforce",
        resource="roster",
        action="read",
        description="View department capacity and workforce shift rosters.",
    ),
    PermissionSeed(
        code="workforce.roster.manage",
        module="workforce",
        resource="roster",
        action="manage",
        description="Manage shift schedules and crew allocations.",
    ),
    # finance (5)
    PermissionSeed(
        code="finance.invoice.read",
        module="finance",
        resource="invoice",
        action="read",
        description="View invoices, billing milestones, and receivables aging.",
    ),
    PermissionSeed(
        code="finance.invoice.create",
        module="finance",
        resource="invoice",
        action="create",
        description="Prepare draft invoices from approved milestones.",
    ),
    PermissionSeed(
        code="finance.invoice.issue",
        module="finance",
        resource="invoice",
        action="issue",
        description="Finalise and issue official invoices to clients.",
    ),
    PermissionSeed(
        code="finance.receivables.reconcile",
        module="finance",
        resource="receivables",
        action="reconcile",
        description="Record and reconcile client receivable settlements.",
    ),
    PermissionSeed(
        code="finance.ledger.export",
        module="finance",
        resource="ledger",
        action="export",
        description="Export financial ledger and aging reports.",
    ),
    # government_tenders (4)
    PermissionSeed(
        code="government_tenders.bid.read",
        module="government_tenders",
        resource="bid",
        action="read",
        description="View public procurement tenders and compliance checklists.",
    ),
    PermissionSeed(
        code="government_tenders.bid.create",
        module="government_tenders",
        resource="bid",
        action="create",
        description="Register new government tender opportunities.",
    ),
    PermissionSeed(
        code="government_tenders.bid.update",
        module="government_tenders",
        resource="bid",
        action="update",
        description="Update tender bid documents and compliance progress.",
    ),
    PermissionSeed(
        code="government_tenders.bid.submit",
        module="government_tenders",
        resource="bid",
        action="submit",
        description="Authorise final submission lock on tender dossiers.",
    ),
    # documents (3)
    PermissionSeed(
        code="documents.file.read",
        module="documents",
        resource="file",
        action="read",
        description="View controlled company documents and technical drawings.",
    ),
    PermissionSeed(
        code="documents.file.upload",
        module="documents",
        resource="file",
        action="upload",
        description="Upload document revisions into controlled collections.",
    ),
    PermissionSeed(
        code="documents.file.approve",
        module="documents",
        resource="file",
        action="approve",
        description="Approve controlled drawings, SOPs, and contract revisions.",
    ),
    # ai_automations (2)
    PermissionSeed(
        code="ai_automations.rule.read",
        module="ai_automations",
        resource="rule",
        action="read",
        description="View operational automation rules and execution logs.",
    ),
    PermissionSeed(
        code="ai_automations.rule.manage",
        module="ai_automations",
        resource="rule",
        action="manage",
        description="Configure automation triggers and notification rules.",
    ),
    # administration (8)
    PermissionSeed(
        code="administration.organisation.read",
        module="administration",
        resource="organisation",
        action="read",
        description="View organisation profile and governance configuration.",
    ),
    PermissionSeed(
        code="administration.organisation.update",
        module="administration",
        resource="organisation",
        action="update",
        description="Update organisation metadata and non-secret settings.",
    ),
    PermissionSeed(
        code="administration.department.manage",
        module="administration",
        resource="department",
        action="manage",
        description="Create and manage organisation departments.",
    ),
    PermissionSeed(
        code="administration.membership.read",
        module="administration",
        resource="membership",
        action="read",
        description="View organisation memberships and department assignments.",
    ),
    PermissionSeed(
        code="administration.membership.manage",
        module="administration",
        resource="membership",
        action="manage",
        description="Invite, activate, suspend, and revoke organisation memberships.",
    ),
    PermissionSeed(
        code="administration.role.read",
        module="administration",
        resource="role",
        action="read",
        description="View organisation roles and assigned permissions.",
    ),
    PermissionSeed(
        code="administration.role.manage",
        module="administration",
        resource="role",
        action="manage",
        description="Create custom roles and manage role-permission assignments.",
    ),
    PermissionSeed(
        code="administration.audit_log.read",
        module="administration",
        resource="audit_log",
        action="read",
        description="Inspect organisation-scoped immutable audit logs.",
    ),
    # settings (2)
    PermissionSeed(
        code="settings.workspace.read",
        module="settings",
        resource="workspace",
        action="read",
        description="View system and workspace preferences.",
    ),
    PermissionSeed(
        code="settings.workspace.update",
        module="settings",
        resource="workspace",
        action="update",
        description="Update workspace preferences and diagnostics settings.",
    ),
)
