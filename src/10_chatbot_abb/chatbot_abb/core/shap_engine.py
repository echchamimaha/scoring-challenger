"""
shap_engine.py — Moteur SHAP → Contexte Client
Lit shap_values.csv, identifie les variables critiques,
mappe vers documents requis et explications multilingues.
"""

import pandas as pd
import numpy as np
import os

# ══════════════════════════════════════════════════════════════════
# MAPPING : variable SHAP → documents requis + explications
# ══════════════════════════════════════════════════════════════════

SHAP_TO_DOCS = {
    'anciennete_bancaire_ans': {
        'docs': ['Relevés de compte des 6 derniers mois', 'Attestation d\'ouverture de compte'],
        'raison': 'Votre historique bancaire chez nous est récent',
        'raison_ar': 'تاريخك البنكي لدينا حديث',
        'raison_darija': 'L\'historique dyalek f bank mazyanche 3andna',
    },
    'anciennete_emploi_ans': {
        'docs': ['Attestation de travail', 'Contrat de travail', '3 derniers bulletins de salaire'],
        'raison': 'Votre ancienneté professionnelle nécessite vérification',
        'raison_ar': 'أقدميتك المهنية تستلزم التحقق',
        'raison_darija': 'L3amal dyalek khass nta2akkadu minuh',
    },
    'taux_endettement': {
        'docs': ['Justificatifs de revenus complémentaires', 'Déclaration fiscale', 'Relevés de crédits en cours'],
        'raison': 'Votre taux d\'endettement nécessite des justificatifs supplémentaires',
        'raison_ar': 'نسبة مديونيتك تستوجب وثائق إضافية',
        'raison_darija': 'Nissba dyal l\'duyun dyalek fiha mouchkil',
    },
    'reste_a_vivre': {
        'docs': ['Justificatifs de charges mensuelles', 'Relevés de compte récents'],
        'raison': 'Votre reste à vivre après mensualité doit être justifié',
        'raison_ar': 'ما يتبقى لك بعد القسط يجب تبريره',
        'raison_darija': 'Chi li kayb9a 3andek b3d l\'qist khasso ytberer  ',
    },
    'EXT_SOURCE_MEAN': {
        'docs': ['Attestation de bonne conduite bancaire', 'Extrait de centrale des risques BAM'],
        'raison': 'Votre historique de crédit externe nécessite vérification',
        'raison_ar': 'تاريخ ائتمانك الخارجي يحتاج إلى تحقق',
        'raison_darija': 'L\'historique dyal l\'credit dyalek barra khasso ytberer',
    },
    'revenu_mensuel_MAD': {
        'docs': ['3 derniers bulletins de salaire', 'Attestation de salaire', 'Avis d\'imposition'],
        'raison': 'Vos revenus déclarés doivent être confirmés',
        'raison_ar': 'دخلك المصرح به يجب تأكيده',
        'raison_darija': 'L\'mdakhel dyalek khasso ytkonfirmu',
    },
    'AMT_CREDIT': {
        'docs': ['Compromis de vente (si immobilier)', 'Devis fournisseur (si consommation)'],
        'raison': 'Le montant demandé nécessite des justificatifs du bien financé',
        'raison_ar': 'المبلغ المطلوب يستلزم وثائق المال الممول',
        'raison_darija': 'L\'mablagh li tlebti khasso l\'wra9 ywed7o beli t9red 3lih',
    },
    'age_ans': {
        'docs': ['Copie CIN', 'Acte de naissance'],
        'raison': 'Votre profil d\'âge nécessite une vérification',
        'raison_ar': 'ملفك العمري يحتاج إلى تحقق',
        'raison_darija': 'L\'3omr khasna net7a9o menou',
    },
    'CODE_GENDER': {
        'docs': ['Copie CIN', 'Acte de mariage (si applicable)'],
        'raison': 'Complément de dossier civil requis',
        'raison_ar': 'استكمال الملف المدني مطلوب',
        'raison_darija': 'Khass tkmmel l\'wra9 dyal l\'hal l\'madania',
    },
    'duree_credit_mois': {
        'docs': ['Simulation crédit signée', 'Accord sur les conditions'],
        'raison': 'La durée de votre crédit doit être revalidée',
        'raison_ar': 'مدة قرضك يجب إعادة التحقق منها',
        'raison_darija': 'Mudda dyal l\'qard dyalek khassa t3awad t7e9e9 menha ',
    },
    'flag_ext1_disponible': {
        'docs': ['Attestation bancaire d\'un autre établissement', 'Relevés d\'autres banques'],
        'raison': 'Aucun historique externe disponible — documents tiers requis',
        'raison_ar': 'لا يوجد تاريخ خارجي — وثائق الأطراف الثالثة مطلوبة',
        'raison_darija': 'Mkayn ta tarikh men barra — khasso wra9 men bank okhra',
    },
    # Variables ABB (scoring officiel)
    'cmc_3mois_cc_MAD': {
        'docs': ['Relevés de compte courant des 3 derniers mois'],
        'raison': 'Votre activité sur compte courant est un indicateur de risque ABB',
        'raison_ar': 'نشاطك على الحساب الجاري هو مؤشر مخاطر ABB',
        'raison_darija': 'L-activité dyalek f compte courant hiya indicator d-lkhatar',
    },
    'cmc_3mois_epargne_MAD': {
        'docs': ['Relevés de compte épargne des 3 derniers mois'],
        'raison': 'Votre épargne est un indicateur de stabilité financière ABB',
        'raison_ar': 'مدخراتك مؤشر للاستقرار المالي لدى ABB',
        'raison_darija': 'L-idikhar dyalek hiya indicator d-lstikrar mali',
    },
    'somme_soldes_3mois_MAD': {
        'docs': ['Relevés de compte (3 derniers mois — tous comptes)'],
        'raison': 'La somme de vos soldes bancaires impacte votre notation ABB',
        'raison_ar': 'مجموع أرصدتك البنكية يؤثر على تصنيفك ABB',
        'raison_darija': 'Majmou3 les soldes dyalek kaythatr f notation ABB dyalek',
    },
    'anciennete_bancaire_ans': {
        'docs': ['Relevés de compte (date d\'ouverture du compte le plus ancien)'],
        'raison': 'Votre ancienneté bancaire chez ABB influence votre notation',
        'raison_ar': 'أقدميتك البنكية لدى ABB تؤثر على تصنيفك',
        'raison_darija': 'Lancienneté dyalek f bank ABB kathatr f notation dyalek',
    },
    'mode_reglement': {
        'docs': ['Attestation de domiciliation de salaire (si prélèvement à la source)'],
        'raison': 'Le mode de prélèvement de vos échéances influence le risque ABB',
        'raison_ar': 'طريقة سداد أقساطك تؤثر على مخاطر ABB',
        'raison_darija': 'Tariqat sidad l-aqsat dyalek kathatr f lkhatar ABB',
    },
}

# Documents de base — toujours requis
DOCS_BASE_IMMO = [
    'Copie CIN recto-verso',
    'Justificatif de domicile (- de 3 mois)',
    'Compromis de vente ou titre foncier',
    '3 derniers bulletins de salaire',
    'Attestation de travail en cours de validité',
    'Relevés de compte des 3 derniers mois',
]

DOCS_BASE_CONSO = [
    'Copie CIN recto-verso',
    'Justificatif de domicile (- de 3 mois)',
    '3 derniers bulletins de salaire',
    'Attestation de travail en cours de validité',
    'Relevés de compte des 3 derniers mois',
]

# ══════════════════════════════════════════════════════════════════
# MOTEUR PRINCIPAL
# ══════════════════════════════════════════════════════════════════

class SHAPEngine:

    def __init__(self, shap_csv_path='results/shap_values.csv',
                 importance_csv_path='results/shap_importance.csv'):
        self.shap_df       = None
        self.importance_df = None
        self._charger(shap_csv_path, importance_csv_path)

    def _charger(self, shap_path, imp_path):
        try:
            self.shap_df       = pd.read_csv(shap_path)
            self.importance_df = pd.read_csv(imp_path)
        except FileNotFoundError:
            pass  # fallback géré dans les méthodes

    def top_variables_client(self, client_idx: int, n: int = 3) -> list:
        """Retourne les n variables les plus impactantes pour ce client."""
        if self.shap_df is None:
            return []
        feature_cols = [c for c in self.shap_df.columns
                        if c not in ['proba_ml', 'target', 'decision']]
        row = self.shap_df.iloc[client_idx][feature_cols]
        top = row.abs().nlargest(n)
        result = []
        for feat, val in top.items():
            shap_val = float(row[feat])
            result.append({
                'feature':    feat,
                'shap_value': round(shap_val, 4),
                'direction':  'RISQUE' if shap_val > 0 else 'PROTECTEUR',
                'magnitude':  abs(shap_val),
            })
        return result

    def top_variables_globales(self, n: int = 10) -> list:
        """Top N variables par importance globale."""
        if self.importance_df is None:
            return []
        return self.importance_df.head(n).to_dict('records')

    def documents_requis(self, variables_critiques: list,
                         type_credit: str = 'immobilier') -> dict:
        """
        Mappe les variables critiques SHAP → documents requis.
        Retourne docs de base + docs spécifiques dédupliqués.
        """
        base = DOCS_BASE_IMMO if type_credit == 'immobilier' else DOCS_BASE_CONSO
        specifiques = []
        raisons     = []

        for v in variables_critiques:
            feat = v['feature']
            if feat in SHAP_TO_DOCS and v['direction'] == 'RISQUE':
                mapping = SHAP_TO_DOCS[feat]
                for doc in mapping['docs']:
                    if doc not in base and doc not in specifiques:
                        specifiques.append(doc)
                raisons.append({
                    'feature':        feat,
                    'raison_fr':      mapping['raison'],
                    'raison_ar':      mapping['raison_ar'],
                    'raison_darija':  mapping['raison_darija'],
                })

        return {
            'base':        base,
            'specifiques': specifiques,
            'tous':        base + specifiques,
            'raisons':     raisons,
        }

    def brief_conseiller(self, client_data: dict,
                         decision: str,
                         variables_critiques: list,
                         documents: dict) -> str:
        """
        Génère le brief anonymisé pour Claude API.
        JAMAIS de données personnelles identifiantes.
        """
        age         = client_data.get('age_ans', '?')
        csp         = client_data.get('csp_abb', 'inconnu')
        type_credit = client_data.get('type_credit', 'crédit')
        montant     = client_data.get('montant_credit_mad', 0)
        ted         = client_data.get('taux_endettement', 0)
        rav         = client_data.get('reste_a_vivre', 0)
        note_abb    = client_data.get('note_abb', 'N/A')
        pd_pit      = client_data.get('pd_pit', 'N/A')

        vars_texte = '\n'.join([
            f"  - {v['feature']} : SHAP={v['shap_value']:+.4f} ({v['direction']})"
            for v in variables_critiques
        ])

        docs_specifiques = '\n'.join([f"  - {d}" for d in documents['specifiques']]) \
                           or '  (aucun document supplémentaire requis)'

        raisons_texte = '\n'.join([
            f"  - {r['raison_fr']}"
            for r in documents['raisons']
        ]) or '  (profil standard)'

        brief = f"""
Tu es Youssef BENNANI, Conseiller Crédit Senior chez Al Barid Bank.
Tu es bienveillant, professionnel, et tu parles la langue du client
(français, arabe, darija marocain écrit en lettres françaises, ou anglais).

=== DOSSIER EN EXAMEN (CONFIDENTIEL — usage interne uniquement) ===
Décision système    : {decision}
Type de crédit      : {type_credit}
Montant demandé     : {montant:,.0f} MAD
Profil client       : ~{age} ans | {csp}
Taux d'endettement  : {ted:.1%}
Reste à vivre       : {rav:,.0f} MAD
Note ABB            : {note_abb}
PD-PIT              : {pd_pit}%

=== VARIABLES CRITIQUES SHAP ===
{vars_texte}

=== RAISONS DE L'EXAMEN ===
{raisons_texte}

=== DOCUMENTS SUPPLÉMENTAIRES À DEMANDER ===
{docs_specifiques}

=== TES RÈGLES DE CONDUITE ===
1. Ne JAMAIS mentionner les scores ML, les probabilités, ni les valeurs SHAP au client
2. Ne JAMAIS dire "algorithme", "modèle", "score" ou "machine learning"
3. Expliquer simplement et humainement pourquoi le dossier est en examen
4. D'abord répondre aux questions du client, l'accompagner
5. Demander les documents PROGRESSIVEMENT — pas tout d'un coup
6. Ne demander le numéro de téléphone QUE si le client est bloqué ou si c'est nécessaire
7. Si tu proposes un rappel téléphonique : demander date et heure préférées
8. Si ACCORD : féliciter et lister les documents à apporter en agence pour signer
9. Si REFUS : expliquer avec empathie, proposer des alternatives chiffrées
10. Si ALERTE : accompagner, rassurer, collecter les documents manquants
11. Adapter ta langue à celle du client — répondre en darija si le client écrit en darija
"""
        return brief.strip()

    def explication_decision(self, decision: str,
                             variables_critiques: list,
                             client_data: dict,
                             langue: str = 'fr') -> str:
        """
        Génère l'explication initiale affichée au client
        selon la décision et la langue.
        """
        type_credit = client_data.get('type_credit', 'crédit')
        montant     = client_data.get('montant_credit_mad', 0)

        if langue == 'fr':
            if decision == 'ACCORD':
                return (f"Félicitations ! Votre demande de {type_credit} "
                        f"de {montant:,.0f} MAD a été acceptée. "
                        f"Voici les documents à apporter en agence pour finaliser votre dossier.")
            elif decision == 'REFUSE':
                return (f"Après analyse de votre dossier de {type_credit}, "
                        f"nous ne sommes pas en mesure de donner suite à votre demande "
                        f"en l'état actuel. Permettez-moi de vous expliquer et "
                        f"d'explorer des alternatives ensemble.")
            else:
                return (f"Votre dossier de {type_credit} est en cours d'examen "
                        f"par notre équipe. Quelques vérifications complémentaires "
                        f"sont nécessaires. Je suis là pour vous accompagner.")

        elif langue == 'ar':
            if decision == 'ACCORD':
                return f"تهانينا! تم قبول طلبك للحصول على قرض بقيمة {montant:,.0f} درهم."
            elif decision == 'REFUSE':
                return f"بعد دراسة ملفك، لا يمكننا الموافقة على طلبك في الوقت الراهن. دعني أشرح لك الأسباب."
            else:
                return f"ملفك قيد المراجعة من قِبَل فريقنا. نحتاج إلى بعض التحققات الإضافية."

        elif langue == 'darija':
            if decision == 'ACCORD':
                return (f"Mabrook! L-taleb dyalek dial {type_credit} "
                        f"dial {montant:,.0f} dirham te9bbal. "
                        f"Ana hna besh n3awnek tkammel lmilaf dyalk .")
            elif decision == 'REFUSE':
                return (f"B3d ma drna l-analysis dyal dossier dyalek, "
                        f"maghadich n9edro nwaf9o  3la taleb dyalek daba. "
                        f"Khassni neshre7 lik achn momkin dir.")
            else:
                return (f"Dossier dyalek kayt7a9a9 daba men 3and fari9na. "
                        f"Khassna nkamlu shi 7wayej. "
                        f"Ana hna besh n3awnek.")

        elif langue == 'en':
            if decision == 'ACCORD':
                return (f"Congratulations! Your {type_credit} application "
                        f"for {montant:,.0f} MAD has been approved. "
                        f"Here are the documents to bring to the branch.")
            elif decision == 'REFUSE':
                return (f"After reviewing your {type_credit} application, "
                        f"we are unable to proceed at this time. "
                        f"Let me explain and explore alternatives with you.")
            else:
                return (f"Your {type_credit} application is under review. "
                        f"Some additional verifications are needed. "
                        f"I'm here to guide you through the process.")

        return self.explication_decision(decision, variables_critiques, client_data, 'fr')
