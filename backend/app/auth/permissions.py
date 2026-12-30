"""Code-owned action catalogue and general rights (never record/workflow authority)."""

from collections.abc import Mapping, Set
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class Permission:
    key: str
    label: str
    group: str
    defaults: frozenset[str]
    profiles: frozenset[str]
    dependencies: tuple[str, ...]
    restriction: str


OPERATIONAL = frozenset(("AGENT_SAISIE", "AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF"))
READERS = frozenset(
    (
        "AGENT_SAISIE",
        "AGENT_VERIFICATEUR",
        "GARDE_DES_SCEAUX",
        "OBSERVATEUR",
        "PARTENAIRE",
        "VALIDATEUR_DEFINITIF",
    )
)
AGENT = frozenset(("AGENT_SAISIE",))
SUPERVISOR = frozenset(("AGENT_VERIFICATEUR",))
VALIDATOR = frozenset(("VALIDATEUR_DEFINITIF",))
ADMIN = frozenset(("ADMIN_PLATEFORME",))

# Action catalogue approved in the December 30 permission-splitting plan.
_DEFINITIONS: tuple[Permission, ...] = (
    Permission(
        "partner.read",
        "Consulter les partenaires",
        "Partenaires",
        READERS,
        READERS,
        (),
        (
            "Portée de profil ; brouillon initial limité au "
            "créateur/affectés, aucun brouillon non soumis pour G/O/P."
        ),
    ),
    Permission(
        "project.read",
        "Consulter les projets",
        "Projets",
        READERS,
        READERS,
        ("partner.read",),
        (
            "Portée de profil ; brouillon initial limité au "
            "créateur/affectés, aucun brouillon non soumis pour G/O/P."
        ),
    ),
    Permission(
        "pta.read",
        "Consulter les PTA",
        "PTA",
        READERS,
        READERS,
        ("project.read",),
        (
            "Portée de profil ; brouillon initial limité au "
            "créateur/affectés, aucun brouillon non soumis pour G/O/P."
        ),
    ),
    Permission(
        "activity.read",
        "Consulter les activités et leur programmation",
        "Programmation",
        READERS,
        READERS,
        ("pta.read",),
        (
            "Portée de profil ; brouillon initial limité au "
            "créateur/affectés, aucun brouillon non soumis pour G/O/P."
        ),
    ),
    Permission(
        "execution.read",
        "Consulter les réalisations",
        "Réalisation",
        READERS,
        READERS,
        ("activity.read",),
        (
            "Portée de profil ; brouillon initial limité au "
            "créateur/affectés, aucun brouillon non soumis pour G/O/P."
        ),
    ),
    Permission(
        "expense.read",
        "Consulter les dépenses",
        "Dépenses",
        READERS,
        READERS,
        ("execution.read",),
        (
            "Portée de profil ; brouillon initial limité au "
            "créateur/affectés, aucun brouillon non soumis pour G/O/P."
        ),
    ),
    Permission(
        "finance.read",
        "Consulter les demandes et règlements financiers",
        "Demandes financières",
        READERS,
        READERS,
        ("activity.read",),
        (
            "Portée de profil ; brouillon initial limité au "
            "créateur/affectés, aucun brouillon non soumis pour G/O/P."
        ),
    ),
    Permission(
        "partner.create",
        "Créer un partenaire",
        "Partenaires",
        VALIDATOR,
        OPERATIONAL,
        ("partner.read",),
        "Lecture du module ; aucune désactivation nouvelle.",
    ),
    Permission(
        "partner.edit",
        "Modifier un partenaire",
        "Partenaires",
        VALIDATOR,
        OPERATIONAL,
        ("partner.read",),
        "Lecture du module ; aucune désactivation nouvelle.",
    ),
    Permission(
        "project.create",
        "Créer un projet",
        "Projets",
        VALIDATOR,
        OPERATIONAL,
        ("project.read",),
        "Lecture du module ; Partenaire immuable, un Projet actif.",
    ),
    Permission(
        "project.edit",
        "Modifier un projet",
        "Projets",
        VALIDATOR,
        OPERATIONAL,
        ("project.read",),
        "Lecture du module ; Partenaire immuable, un Projet actif.",
    ),
    Permission(
        "project.close",
        "Clore un Projet",
        "Projets",
        VALIDATOR,
        OPERATIONAL,
        ("project.read",),
        "Lecture du module ; aucun dossier inachevé, jamais réouvrir.",
    ),
    Permission(
        "pta.create",
        "Créer un PTA",
        "PTA",
        frozenset(("AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF")),
        OPERATIONAL,
        ("pta.read",),
        "Lecture du module ; Projet/année fixes.",
    ),
    Permission(
        "pta.edit",
        "Modifier un PTA",
        "PTA",
        frozenset(("AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF")),
        OPERATIONAL,
        ("pta.read",),
        "Lecture du module ; Projet/année fixes.",
    ),
    Permission(
        "category.create",
        "Créer une catégorie de tâche",
        "Programmation",
        frozenset(("AGENT_SAISIE", "VALIDATEUR_DEFINITIF")),
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; pas une contribution à l’activité.",
    ),
    Permission(
        "activity.create",
        "Créer une activité ou fiche initiale",
        "Programmation",
        OPERATIONAL,
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; PTA existant ; fiche seule sans contribution au contenu.",
    ),
    Permission(
        "activity.assign",
        "Gérer les responsables de l’activité",
        "Programmation",
        frozenset(("AGENT_VERIFICATEUR", "VALIDATEUR_DEFINITIF")),
        OPERATIONAL,
        ("activity.read",),
        (
            "Lecture du module ; responsables éligibles à l’action et au "
            "périmètre, conserver au moins un responsable."
        ),
    ),
    Permission(
        "planning.edit",
        "Saisir/corriger le plan et gérer tâches/sous-tâches",
        "Programmation",
        AGENT,
        OPERATIONAL,
        ("activity.read",),
        (
            "Lecture du module ; affectation, état éditable, contribution "
            "tracée ; retrait d’items non commencés selon révision, jamais "
            "suppression globale d’activité."
        ),
    ),
    Permission(
        "planning.submit",
        "Soumettre le plan",
        "Programmation",
        AGENT,
        OPERATIONAL,
        ("activity.read",),
        (
            "Lecture du module ; affectation, complétude et équilibre ; "
            "soumission rend contributeur."
        ),
    ),
    Permission(
        "planning.amend",
        "Proposer/modifier une révision approuvée",
        "Programmation",
        AGENT,
        OPERATIONAL,
        ("planning.edit",),
        "Modification de programmation ; préserver baseline, raison et gel financier.",
    ),
    Permission(
        "planning.transfer",
        "Demander le transfert vers un PTA ultérieur",
        "Programmation",
        AGENT,
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; affectation, même Projet, dates et PTA existants.",
    ),
    Permission(
        "planning.withdraw",
        "Demander le retrait d’une activité",
        "Programmation",
        AGENT,
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; affectation, ni exécution ni traitement financier.",
    ),
    Permission(
        "planning.cancel_request",
        "Annuler une demande de modification/transfert/retrait",
        "Programmation",
        AGENT,
        OPERATIONAL,
        ("activity.read",),
        (
            "Lecture du module ; affectation, demande annulable et motif, "
            "preuves conservées."
        ),
    ),
    Permission(
        "planning.prevalidate",
        "Prévalider la programmation et ses demandes",
        "Programmation",
        SUPERVISOR,
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; étape et non-contribution, exception de fiche initiale.",
    ),
    Permission(
        "planning.return_first",
        "Retourner la programmation au premier examen",
        "Programmation",
        SUPERVISOR,
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; mêmes restrictions d’éligibilité que le premier examen.",
    ),
    Permission(
        "planning.approve",
        "Valider définitivement la programmation et ses demandes",
        "Programmation",
        VALIDATOR,
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; réviseur distinct du prévalidateur et non- contributeur.",
    ),
    Permission(
        "planning.return_final",
        "Retourner la programmation à l’examen final",
        "Programmation",
        VALIDATOR,
        OPERATIONAL,
        ("activity.read",),
        "Lecture du module ; mêmes restrictions d’éligibilité que l’examen final.",
    ),
    Permission(
        "execution.progress",
        "Enregistrer l’avancement physique",
        "Réalisation",
        AGENT,
        OPERATIONAL,
        ("execution.read",),
        "Lecture du module ; affectation, version approuvée et date de début atteinte.",
    ),
    Permission(
        "expense.record",
        "Enregistrer une dépense",
        "Dépenses",
        AGENT,
        OPERATIONAL,
        ("expense.read",),
        (
            "Lecture du module ; affectation, exact XOF, motif de correction "
            "et gel respecté."
        ),
    ),
    Permission(
        "expense.correct",
        "Corriger une dépense non figée",
        "Dépenses",
        AGENT,
        OPERATIONAL,
        ("expense.read",),
        (
            "Lecture du module ; affectation, exact XOF, motif de correction "
            "et gel respecté."
        ),
    ),
    Permission(
        "expense_correction.edit",
        "Préparer une correction financière examinée",
        "Dépenses",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation, avant virement effectif, "
            "plafonds et auteurs figés."
        ),
    ),
    Permission(
        "expense_correction.submit",
        "Soumettre cette correction",
        "Dépenses",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation, avant virement effectif, "
            "plafonds et auteurs figés."
        ),
    ),
    Permission(
        "funding.request",
        "Demander un financement complémentaire",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Lecture du module ; affectation, incrément positif lié à révision approuvée.",
    ),
    Permission(
        "disbursement.request",
        "Demander un décaissement",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Lecture du module ; affectation, dépenses finales et solde disponibles.",
    ),
    Permission(
        "transfer.request",
        "Demander un virement",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Lecture du module ; affectation, décaissement approuvé disponible.",
    ),
    Permission(
        "transfer.declare",
        "Déclarer le virement externe",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation, montant approuvé exact ; aucun "
            "paiement bancaire exécuté."
        ),
    ),
    Permission(
        "transfer.correct_declaration",
        "Corriger date/note de virement",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Lecture du module ; affectation, motif, avant Reversement/clôture.",
    ),
    Permission(
        "repayment.request",
        "Demander le Reversement calculé",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Lecture du module ; responsabilité actuelle ou à la clôture, montant serveur.",
    ),
    Permission(
        "repayment.declare",
        "Déclarer le Reversement externe",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; approbation, responsable actuel/de clôture ;"
            " après clôture permis."
        ),
    ),
    Permission(
        "repayment.correct_declaration",
        "Corriger date/note de Reversement",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Lecture du module ; motif, responsabilité conservée après clôture.",
    ),
    Permission(
        "zero_spending.declare",
        "Soumettre une déclaration de dépense nulle",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Lecture du module ; affectation, tâches terminées et zéro explicite.",
    ),
    Permission(
        "funding.cancel_request",
        "Annuler : financement complémentaire",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation ou exception Reversement, motif,"
            " état autorisé."
        ),
    ),
    Permission(
        "disbursement.cancel_request",
        "Annuler : décaissement",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation ou exception Reversement, motif,"
            " état autorisé."
        ),
    ),
    Permission(
        "transfer.cancel_request",
        "Annuler : virement",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation ou exception Reversement, motif,"
            " état autorisé."
        ),
    ),
    Permission(
        "repayment.cancel_request",
        "Annuler : reversement",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation ou exception Reversement, motif,"
            " état autorisé."
        ),
    ),
    Permission(
        "zero_spending.cancel_request",
        "Annuler : dépense nulle",
        "Demandes financières",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation ou exception Reversement, motif,"
            " état autorisé."
        ),
    ),
    Permission(
        "expense_correction.cancel_request",
        "Annuler : correction financière",
        "Dépenses",
        AGENT,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        (
            "Lecture du module ; affectation ou exception Reversement, motif,"
            " état autorisé."
        ),
    ),
    Permission(
        "activity.close",
        "Clore l’activité",
        "Réalisation",
        AGENT,
        OPERATIONAL,
        ("execution.read", "expense.read", "finance.read"),
        (
            "Lecture du module ; affectation et contrôles financiers ; "
            "Reversement non bloquant."
        ),
    ),
    Permission(
        "document.read",
        "Consulter la liste et les informations des pièces",
        "Documents",
        READERS,
        READERS,
        ("activity.read",),
        "Lecture du module ; provenance, état parent, retrait et Partenaire.",
    ),
    Permission(
        "document.download",
        "Ouvrir ou télécharger le contenu d’une pièce",
        "Documents",
        READERS,
        READERS,
        ("document.read",),
        "Lecture du module ; provenance, état parent, retrait et Partenaire.",
    ),
    Permission(
        "document.upload",
        "Ajouter une pièce ou correction documentaire",
        "Documents",
        OPERATIONAL,
        OPERATIONAL,
        ("activity.read",),
        (
            "Lecture du module ; affectation pour travail d’exécution, état ;"
            " exception Reversement post-clôture."
        ),
    ),
    Permission(
        "document.withdraw_own",
        "Retirer sa propre pièce",
        "Documents",
        frozenset(("AGENT_SAISIE", "VALIDATEUR_DEFINITIF")),
        OPERATIONAL,
        ("document.read",),
        "`document.read` ; motif, état et auteur ; pas de restauration.",
    ),
    Permission(
        "document.withdraw_any",
        "Retirer une pièce autorisée de tout auteur",
        "Documents",
        VALIDATOR,
        OPERATIONAL,
        ("document.read",),
        "`document.read` ; motif, retrait après clôture selon règle de preuve.",
    ),
    Permission(
        "history.activity_read",
        "Consulter l’historique métier interne du dossier",
        "Historique",
        frozenset(
            (
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "VALIDATEUR_DEFINITIF",
            )
        ),
        frozenset(
            (
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "VALIDATEUR_DEFINITIF",
            )
        ),
        ("activity.read",),
        (
            "Lecture du module ; projection filtrée par version/périmètre. "
            "PTF exclu de cet historique interne."
        ),
    ),
    Permission(
        "history.business_global",
        "Consulter l’historique métier global autorisé",
        "Historique",
        frozenset(
            (
                "ADMIN_PLATEFORME",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "VALIDATEUR_DEFINITIF",
            )
        ),
        frozenset(
            (
                "ADMIN_PLATEFORME",
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "VALIDATEUR_DEFINITIF",
            )
        ),
        ("activity.read",),
        (
            "Pour M/G/O : Lecture du module et portée correspondante ; V "
            "garde sa projection restreinte. ADM conserve son audit global "
            "immuable sans dépendance à Lecture du module ni accès aux pages "
            "métier."
        ),
    ),
    Permission(
        "history.business_export",
        "Exporter cet historique",
        "Historique",
        frozenset(
            (
                "ADMIN_PLATEFORME",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "VALIDATEUR_DEFINITIF",
            )
        ),
        frozenset(
            (
                "ADMIN_PLATEFORME",
                "AGENT_SAISIE",
                "AGENT_VERIFICATEUR",
                "GARDE_DES_SCEAUX",
                "OBSERVATEUR",
                "VALIDATEUR_DEFINITIF",
            )
        ),
        ("history.business_global",),
        (
            "Pour M/G/O : Lecture du module et portée correspondante ; V "
            "garde sa projection restreinte. ADM conserve son audit global "
            "immuable sans dépendance à Lecture du module ni accès aux pages "
            "métier."
        ),
    ),
    Permission(
        "pta.export",
        "Exporter un PTA / rapport annuel",
        "PTA",
        READERS,
        READERS,
        ("pta.read",),
        "Lecture du module ; même périmètre et données admissibles que la lecture.",
    ),
    Permission(
        "activity.export",
        "Exporter une fiche activité",
        "Programmation",
        READERS,
        READERS,
        ("activity.read",),
        "Lecture du module ; même périmètre et données admissibles que la lecture.",
    ),
    Permission(
        "dashboard.execution_read",
        "Consulter les synthèses de programmation et réalisation",
        "Tableau de bord",
        READERS,
        READERS,
        ("execution.read",),
        "Lecture du module ; filtrer avant agrégation, pas de nouveaux indicateurs.",
    ),
    Permission(
        "dashboard.finance_read",
        "Consulter les synthèses financières",
        "Tableau de bord",
        READERS,
        READERS,
        ("finance.read", "expense.read"),
        "Lecture du module ; filtrer avant agrégation, pas de nouveaux indicateurs.",
    ),
    Permission(
        "accounts.read",
        "Consulter les comptes sans secrets",
        "Comptes",
        frozenset(("ADMIN_PLATEFORME", "GARDE_DES_SCEAUX")),
        frozenset(("ADMIN_PLATEFORME", "GARDE_DES_SCEAUX")),
        (),
        "Admission et plafond ; G ne modifie rien.",
    ),
    Permission(
        "accounts.manage",
        "Inviter/gérer les comptes standard et leur admission/rôle",
        "Comptes",
        ADMIN,
        ADMIN,
        ("accounts.read",),
        "`accounts.read` ; cible protégée, auto-modification, version et affectations.",
    ),
    Permission(
        "roles.manage",
        "Créer/configurer/restaurer/désactiver les rôles éligibles",
        "Permissions",
        ADMIN,
        ADMIN,
        ("accounts.read",),
        "`accounts.read` ; Admin immuable, native/custom et impact.",
    ),
    Permission(
        "permissions.manage",
        "Gérer les exceptions standard/SSO",
        "Permissions",
        ADMIN,
        ADMIN,
        ("accounts.read",),
        "`accounts.read` ; aucun Admin cible, plafond et dépendances.",
    ),
    Permission(
        "accounts.link_partner",
        "Rattacher le compte PTF à son organisme",
        "Partenaire PTF",
        ADMIN,
        ADMIN,
        ("accounts.read",),
        "`accounts.read` ; profil PTF, audit, zéro données sans lien.",
    ),
    Permission(
        "history.administration_read",
        "Consulter l’historique administratif",
        "Historique",
        frozenset(("ADMIN_PLATEFORME", "GARDE_DES_SCEAUX")),
        frozenset(("ADMIN_PLATEFORME", "GARDE_DES_SCEAUX")),
        (),
        "Aucun secret, projection autorisée ; pas d’édition.",
    ),
    Permission(
        "history.administration_export",
        "Exporter cet historique",
        "Historique",
        frozenset(("ADMIN_PLATEFORME", "GARDE_DES_SCEAUX")),
        frozenset(("ADMIN_PLATEFORME", "GARDE_DES_SCEAUX")),
        ("history.administration_read",),
        "Aucun secret, projection autorisée ; pas d’édition.",
    ),
)
# The six financial workflows have independent grants at each review stage.
_DEFINITIONS += tuple(
    Permission(
        f"{kind}.{action}",
        f"{label} : {name}",
        "Demandes financières",
        defaults,
        OPERATIONAL,
        ("finance.read", "expense.read"),
        "Étape requise, auteurs financiers exclus et réviseurs distincts.",
    )
    for kind, name in (
        ("funding", "financement complémentaire"),
        ("disbursement", "décaissement"),
        ("transfer", "virement"),
        ("repayment", "reversement"),
        ("zero_spending", "dépense nulle"),
        ("expense_correction", "correction de dépense"),
    )
    for action, label, defaults in (
        ("prevalidate", "Prévalider", SUPERVISOR),
        ("return_first", "Retourner au premier examen", SUPERVISOR),
        ("approve", "Valider définitivement", VALIDATOR),
        ("return_final", "Retourner à l’examen final", VALIDATOR),
    )
)
CATALOGUE = MappingProxyType({item.key: item for item in _DEFINITIONS})
PROFILES = frozenset({profile for item in _DEFINITIONS for profile in item.profiles})


@dataclass(frozen=True)
class EffectivePermissions:
    decisions: Mapping[str, str]

    def allows(self, action: str) -> bool:
        return self.reason(action) == "allowed"

    def reason(self, action: str) -> str:
        return self.decisions.get(action, "unknown_action")


def evaluate_permissions(
    *,
    profile: str,
    grants: Set[str],
    exceptions: Mapping[str, str],
    admitted: bool = True,
    active: bool = True,
) -> EffectivePermissions:
    """Deny by default; explicit grants cannot bypass a ceiling or prerequisite.

    The caller separately checks current identity, record scope and workflow.
    Admin's baseline is immutable; neither grants nor exceptions can change it.
    """
    decisions: dict[str, str] = {}

    def decide(key: str) -> str:
        if key in decisions:
            return decisions[key]
        permission = CATALOGUE.get(key)
        if permission is None:
            return "unknown_action"
        if not admitted or not active:
            reason = "access_denied"
        elif profile not in permission.profiles:
            reason = "profile_ceiling"
        elif profile == "ADMIN_PLATEFORME":
            reason = "allowed" if profile in permission.defaults else "profile_ceiling"
        elif exceptions.get(key) == "deny":
            reason = "individual_denial"
        elif key not in grants and exceptions.get(key) != "allow":
            reason = "role_denial"
        elif any(decide(dep) != "allowed" for dep in permission.dependencies):
            reason = "dependency_denied"
        else:
            reason = "allowed"
        decisions[key] = reason
        return reason

    for key in CATALOGUE:
        decide(key)
    return EffectivePermissions(MappingProxyType(decisions))
