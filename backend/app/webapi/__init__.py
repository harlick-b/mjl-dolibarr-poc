from fastapi import APIRouter

from app.webapi.account_administration import router as account_administration_router
from app.webapi.activity_creation import router as activity_creation_router
from app.webapi.activity_detail import router as activity_detail_router
from app.webapi.activity_disbursements import router as activity_disbursements_router
from app.webapi.activity_documents import router as activity_documents_router
from app.webapi.activity_edit import router as activity_edit_router
from app.webapi.activity_execution import router as activity_execution_router
from app.webapi.activity_fiche import router as activity_fiche_router
from app.webapi.activity_funding import router as activity_funding_router
from app.webapi.activity_history import router as activity_history_router
from app.webapi.activity_planning import router as activity_planning_router
from app.webapi.activity_reversement import router as activity_reversement_router
from app.webapi.activity_review_decision import (
    router as activity_review_decision_router,
)
from app.webapi.activity_settlements import router as activity_settlements_router
from app.webapi.activity_submission import router as activity_submission_router
from app.webapi.activity_virements import router as activity_virements_router
from app.webapi.activity_zero_spending import router as activity_zero_spending_router
from app.webapi.annual_pta_export import router as annual_pta_export_router
from app.webapi.assignment_agents import router as assignment_agents_router
from app.webapi.audit_export import router as audit_export_router
from app.webapi.audit_filter_options import router as audit_filter_options_router
from app.webapi.audit_groups import router as audit_groups_router
from app.webapi.audit_history import router as audit_history_router
from app.webapi.authentication import router as authentication_router
from app.webapi.dashboard import router as dashboard_router
from app.webapi.notifications import router as notifications_router
from app.webapi.partner_activities import router as partner_activities_router
from app.webapi.partner_activity_detail import router as partner_activity_detail_router
from app.webapi.partner_activity_documents import (
    router as partner_activity_documents_router,
)
from app.webapi.partner_activity_fiche import router as partner_activity_fiche_router
from app.webapi.partner_profile import router as partner_profile_router
from app.webapi.partner_projects import router as partner_projects_router
from app.webapi.partner_pta_export import router as partner_pta_export_router
from app.webapi.partner_ptas import router as partner_ptas_router
from app.webapi.partners import router as partners_router
from app.webapi.profile import router as profile_router
from app.webapi.projects import router as projects_router
from app.webapi.pta_activities import router as pta_activities_router
from app.webapi.pta_execution import router as pta_execution_router
from app.webapi.ptas import router as ptas_router
from app.webapi.task_categories import router as task_categories_router

router = APIRouter()
router.include_router(dashboard_router)
router.include_router(authentication_router)
router.include_router(account_administration_router)
router.include_router(activity_creation_router)
router.include_router(activity_detail_router)
router.include_router(activity_documents_router)
router.include_router(activity_disbursements_router)
router.include_router(activity_edit_router)
router.include_router(activity_execution_router)
router.include_router(activity_fiche_router)
router.include_router(activity_funding_router)
router.include_router(activity_reversement_router)
router.include_router(activity_virements_router)
router.include_router(activity_history_router)
router.include_router(activity_planning_router)
router.include_router(activity_review_decision_router)
router.include_router(activity_settlements_router)
router.include_router(activity_zero_spending_router)
router.include_router(activity_submission_router)
router.include_router(assignment_agents_router)
router.include_router(annual_pta_export_router)
router.include_router(audit_export_router)
router.include_router(audit_filter_options_router)
router.include_router(audit_history_router)
router.include_router(audit_groups_router)
router.include_router(notifications_router)
router.include_router(partner_activities_router)
router.include_router(partner_activity_detail_router)
router.include_router(partner_activity_documents_router)
router.include_router(partner_activity_fiche_router)
router.include_router(partners_router)
router.include_router(partner_profile_router)
router.include_router(partner_projects_router)
router.include_router(partner_ptas_router)
router.include_router(partner_pta_export_router)
router.include_router(profile_router)
router.include_router(ptas_router)
router.include_router(pta_activities_router)
router.include_router(pta_execution_router)
router.include_router(projects_router)
router.include_router(task_categories_router)
