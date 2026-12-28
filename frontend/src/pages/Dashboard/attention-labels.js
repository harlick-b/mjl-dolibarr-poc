import { strings } from '@/locales/fr/WorkspaceOverview'

export function attentionReason(reason) {
  return (
    {
      draft_to_complete: strings.draftToComplete,
      correction_requested: strings.correctionRequested,
      planning_prevalidation: strings.planningPrevalidation,
      planning_approval: strings.planningApproval,
      funding_prevalidation: strings.fundingPrevalidation,
      funding_approval: strings.fundingApproval,
      disbursement_prevalidation: strings.disbursementPrevalidation,
      disbursement_approval: strings.disbursementApproval,
      zero_spending_prevalidation: strings.zeroSpendingPrevalidation,
      zero_spending_approval: strings.zeroSpendingApproval,
      virement_prevalidation: strings.virementPrevalidation,
      virement_approval: strings.virementApproval,
      reversement_required: strings.reversementRequired,
    }[reason] || strings.actionRequired
  )
}

export function attentionAction(reason, action) {
  return (
    {
      draft_to_complete: strings.completeActivity,
      correction_requested: strings.correctActivity,
      planning_prevalidation: strings.prevalidateActivity,
      planning_approval: strings.approveActivity,
      funding_prevalidation: strings.prevalidateFunding,
      funding_approval: strings.approveFunding,
      disbursement_prevalidation: strings.prevalidateDisbursement,
      disbursement_approval: strings.approveDisbursement,
      zero_spending_prevalidation: strings.prevalidateZeroSpending,
      zero_spending_approval: strings.approveZeroSpending,
      virement_prevalidation: strings.prevalidateVirement,
      virement_approval: strings.approveVirement,
      reversement_required: strings.declareReversement,
    }[reason] ||
    {
      review_planning: strings.reviewPlanning,
      review_finance: strings.reviewFinance,
      declare_reversement: strings.declareReversement,
    }[action] ||
    strings.consult
  )
}
