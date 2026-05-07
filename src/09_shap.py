"""
09_shap.py — INTERPRETABILITE SHAP — VERSION FINALE
PFE Master Data Science & IA — Al Barid Bank 2025/2026

Modele : LightGBM scale_pos_weight (06_lightgbm_tuning.py)
Usage  : Interne uniquement — JAMAIS expose au client

Livrables :
  results/shap_summary_plot.png          -> Beeswarm importance globale
  results/shap_bar_plot.png              -> Bar chart top features
  results/shap_waterfall_Bon_Payeur.png  -> Explication profil favorable
  results/shap_waterfall_Defaut.png      -> Explication profil risque
  results/shap_waterfall_Borderline.png  -> Explication profil alerte
  results/shap_force_plot_global.png     -> Force plot population
  results/shap_values.csv               -> Valeurs SHAP brutes
  results/shap_importance.csv           -> Importance par feature
"""

import pandas as pd
import numpy as np
import os
import shap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
from matplotlib.patches import FancyArrowPatch
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, recall_score, f1_score

# ══════════════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════════════
os.makedirs('results', exist_ok=True)

SEUIL_ML      = 0.55
TOP_N         = 20
RANDOM_SAMPLE = 3000

# Palette ABB officielle — ZERO emoji dans les plots
PALETTE = {
    'bleu':     '#003087',
    'or':       '#E8A000',
    'rouge':    '#D63031',
    'vert':     '#1A9E5A',
    'gris':     '#8896A8',
    'gris_clair':'#F4F6F9',
    'blanc':    '#FFFFFF',
}

# Labels texte — remplace tous les emojis
LABEL_BON     = '[BON PAYEUR]'
LABEL_DEFAUT  = '[DEFAUT]'
LABEL_ALERTE  = '[ALERTE]'
LABEL_INTERNE = 'CONFIDENTIEL — Usage interne Al Barid Bank uniquement'

print("=" * 60)
print("SHAP — INTERPRETABILITE LIGHTGBM — VERSION FINALE")
print("PFE Al Barid Bank 2025/2026")
print("=" * 60)

# ══════════════════════════════════════════════════════════════════
# 1. CHARGEMENT DONNEES
# ══════════════════════════════════════════════════════════════════
print("\n[1/7] Chargement des donnees...")
X_train = pd.read_csv('data/X_train.csv')
X_test  = pd.read_csv('data/X_test.csv')
y_train = pd.read_csv('data/y_train.csv').squeeze()
y_test  = pd.read_csv('data/y_test.csv').squeeze()
print(f"  X_train : {X_train.shape} | X_test : {X_test.shape}")

# ══════════════════════════════════════════════════════════════════
# 2. MODELE
# ══════════════════════════════════════════════════════════════════
print("\n[2/7] Entrainement LightGBM (scale_pos_weight)...")
scale = (y_train == 0).sum() / (y_train == 1).sum()

model = LGBMClassifier(
    n_estimators=200,
    learning_rate=0.05,
    max_depth=6,
    num_leaves=31,
    scale_pos_weight=scale,
    random_state=42,
    verbosity=-1
)
model.fit(X_train, y_train)

y_proba = model.predict_proba(X_test)[:, 1]
y_pred  = (y_proba >= SEUIL_ML).astype(int)

print(f"  AUC    : {roc_auc_score(y_test, y_proba):.4f}")
print(f"  Recall : {recall_score(y_test, y_pred):.4f}")
print(f"  F1     : {f1_score(y_test, y_pred):.4f}")

# ══════════════════════════════════════════════════════════════════
# 3. CALCUL SHAP
# ══════════════════════════════════════════════════════════════════
print(f"\n[3/7] Calcul SHAP ({RANDOM_SAMPLE} clients)...")

rng = np.random.default_rng(42)
idx_sample = rng.choice(len(X_test), size=RANDOM_SAMPLE, replace=False)
X_sample   = X_test.iloc[idx_sample].reset_index(drop=True)
y_sample   = y_test.iloc[idx_sample].reset_index(drop=True)

explainer   = shap.TreeExplainer(model)
shap_output = explainer.shap_values(X_sample)

if isinstance(shap_output, list):
    shap_vals = shap_output[1]
else:
    shap_vals = shap_output

base_value = explainer.expected_value
if isinstance(base_value, (list, np.ndarray)):
    base_value = float(base_value[1])
else:
    base_value = float(base_value)

proba_base = 1 / (1 + np.exp(-base_value))
print(f"  SHAP shape    : {shap_vals.shape}")
print(f"  Expected value: {base_value:.4f}  ({proba_base:.1%} proba moyenne)")

# ══════════════════════════════════════════════════════════════════
# 4. EXPORT CSV
# ══════════════════════════════════════════════════════════════════
print("\n[4/7] Export CSV...")

df_shap = pd.DataFrame(shap_vals, columns=X_test.columns)
probas_sample = model.predict_proba(X_sample)[:, 1]
df_shap['proba_ml']  = probas_sample
df_shap['target']    = y_sample.values
df_shap['decision']  = np.where(probas_sample >= SEUIL_ML, 'DEFAUT', 'BON_PAYEUR')
df_shap.to_csv('results/shap_values.csv', index=False)

df_importance = pd.DataFrame({
    'feature':   X_test.columns,
    'shap_mean': np.abs(shap_vals).mean(axis=0),
}).sort_values('shap_mean', ascending=False).reset_index(drop=True)
df_importance.to_csv('results/shap_importance.csv', index=False)

print(f"  results/shap_values.csv    : {df_shap.shape}")
print(f"  results/shap_importance.csv: OK")

# ══════════════════════════════════════════════════════════════════
# HELPER — style axes commun
# ══════════════════════════════════════════════════════════════════
def style_axes(ax, xlabel='', ylabel=''):
    ax.set_facecolor(PALETTE['blanc'])
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#DDDDDD')
    ax.spines['bottom'].set_color('#DDDDDD')
    ax.tick_params(labelsize=9, colors='#444444')
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10, color='#444444', labelpad=8)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10, color='#444444', labelpad=8)
    ax.grid(axis='x', alpha=0.2, linestyle='--', color='#AAAAAA')


def ajouter_pied(fig, texte=None):
    t = texte or LABEL_INTERNE
    fig.text(0.99, 0.005, t, ha='right', fontsize=7,
             color=PALETTE['gris'], style='italic')


def ajouter_titre(fig, ax, titre, sous_titre=''):
    ax.set_title(titre, fontsize=13, fontweight='bold',
                 pad=14, color=PALETTE['bleu'], loc='left')
    if sous_titre:
        ax.text(0, 1.01, sous_titre, transform=ax.transAxes,
                fontsize=9, color=PALETTE['gris'])


# ══════════════════════════════════════════════════════════════════
# 5. PLOTS
# ══════════════════════════════════════════════════════════════════
print("\n[5/7] Generation des plots...")

# ── PLOT 1 : SUMMARY BEESWARM ────────────────────────────────────
print("  -> Summary plot beeswarm...")

fig, ax = plt.subplots(figsize=(12, 9))
fig.patch.set_facecolor(PALETTE['blanc'])

shap.summary_plot(
    shap_vals, X_sample,
    max_display=TOP_N, show=False,
    plot_type='dot', alpha=0.55,
)
ax = plt.gca()
style_axes(ax, xlabel='Valeur SHAP  —  impact sur la probabilite de defaut')
ax.axvline(0, color=PALETTE['gris'], linewidth=0.8, linestyle='--', alpha=0.6)

# Annotations axe
ax.text(ax.get_xlim()[1] * 0.85, -1.2, 'Risque +',
        color=PALETTE['rouge'], fontsize=9, fontweight='bold')
ax.text(ax.get_xlim()[0] * 0.85, -1.2, 'Risque -',
        color=PALETTE['vert'], fontsize=9, fontweight='bold',
        ha='right')

plt.title(
    'Importance des variables — SHAP Beeswarm\n'
    'LightGBM scale_pos_weight | Al Barid Bank 2025/2026',
    fontsize=13, fontweight='bold',
    color=PALETTE['bleu'], pad=14, loc='left'
)
ajouter_pied(fig)
plt.tight_layout()
plt.savefig('results/shap_summary_plot.png', dpi=150,
            bbox_inches='tight', facecolor=PALETTE['blanc'])
plt.close()
print("  OK results/shap_summary_plot.png")

# ── PLOT 2 : BAR PLOT ────────────────────────────────────────────
print("  -> Bar plot importance...")

top = df_importance.head(TOP_N)
couleurs = []
for i in range(len(top)):
    if i < 3:
        couleurs.append(PALETTE['bleu'])
    elif i < 8:
        couleurs.append(PALETTE['or'])
    else:
        couleurs.append(PALETTE['gris'])

fig, ax = plt.subplots(figsize=(11, 8))
fig.patch.set_facecolor(PALETTE['blanc'])

bars = ax.barh(range(len(top)), top['shap_mean'],
               color=couleurs, edgecolor='white',
               linewidth=0.5, height=0.68)

for i, (val, bar) in enumerate(zip(top['shap_mean'], bars)):
    ax.text(val + max(top['shap_mean']) * 0.01, i,
            f'{val:.4f}', va='center', ha='left',
            fontsize=8, color='#333333')

ax.set_yticks(range(len(top)))
ax.set_yticklabels(top['feature'], fontsize=9)
ax.invert_yaxis()
style_axes(ax, xlabel='Importance SHAP moyenne  |SHAP|')

p1 = mpatches.Patch(color=PALETTE['bleu'], label='Top 3 — Impact critique')
p2 = mpatches.Patch(color=PALETTE['or'],   label='Top 4-8 — Impact fort')
p3 = mpatches.Patch(color=PALETTE['gris'], label='Top 9-20 — Impact modere')
ax.legend(handles=[p1, p2, p3], loc='lower right',
          fontsize=8, framealpha=0.9, frameon=True)

plt.title(
    f'Top {TOP_N} Variables — Importance SHAP Moyenne\n'
    'LightGBM scale_pos_weight | Al Barid Bank 2025/2026',
    fontsize=13, fontweight='bold',
    color=PALETTE['bleu'], pad=14, loc='left'
)
ajouter_pied(fig)
plt.tight_layout()
plt.savefig('results/shap_bar_plot.png', dpi=150,
            bbox_inches='tight', facecolor=PALETTE['blanc'])
plt.close()
print("  OK results/shap_bar_plot.png")

# ── PLOT 3 : WATERFALL — 3 PROFILS ──────────────────────────────
print("  -> Waterfall plots (3 profils)...")

def waterfall_propre(shap_client, data_client, proba, label_profil,
                     label_statut, couleur_statut, fname):
    """
    Waterfall plot 100% custom — zero emoji, style ABB professionnel.
    """
    top_idx  = np.argsort(np.abs(shap_client))[::-1][:12]
    features = [X_test.columns[i] for i in top_idx]
    valeurs  = [shap_client[i]    for i in top_idx]
    feat_vals= [data_client.iloc[i] for i in top_idx]

    fig, ax = plt.subplots(figsize=(13, 8))
    fig.patch.set_facecolor(PALETTE['blanc'])

    couleurs_bars = [PALETTE['rouge'] if v > 0 else PALETTE['vert']
                     for v in valeurs]

    bars = ax.barh(range(len(features)), valeurs,
                   color=couleurs_bars, edgecolor='white',
                   linewidth=0.4, height=0.62, alpha=0.88)

    # Labels sur les barres
    x_max = max(abs(v) for v in valeurs) if valeurs else 1
    for i, (sv, fv, bar) in enumerate(zip(valeurs, feat_vals, bars)):
        sign = '+' if sv >= 0 else ''
        txt  = f'{sign}{sv:.4f}  [val={fv:.2f}]'
        offset = x_max * 0.015
        x_pos  = sv + offset if sv >= 0 else sv - offset
        ha     = 'left'       if sv >= 0 else 'right'
        ax.text(x_pos, i, txt, va='center', ha=ha,
                fontsize=8, color='#222222')

    ax.set_yticks(range(len(features)))
    ax.set_yticklabels(features, fontsize=9)
    ax.invert_yaxis()
    ax.axvline(0, color='#555555', linewidth=1.0)

    style_axes(ax, xlabel='Contribution SHAP  (>0 = risque monte | <0 = risque baisse)')

    # Bande statut en haut — via fig.text avec bbox
    fig.text(
        0.855, 0.965, f'{label_statut}',
        ha='center', va='center', fontsize=11,
        fontweight='bold', color=couleur_statut,
        transform=fig.transFigure,
        bbox=dict(
            boxstyle='round,pad=0.4',
            facecolor=couleur_statut,
            alpha=0.12,
            edgecolor=couleur_statut,
            linewidth=1.5,
        )
    )

    # Legende
    p_rouge = mpatches.Patch(color=PALETTE['rouge'],
                              label='Augmente le risque de defaut')
    p_vert  = mpatches.Patch(color=PALETTE['vert'],
                              label='Reduit le risque de defaut')
    ax.legend(handles=[p_rouge, p_vert], loc='lower right',
              fontsize=9, framealpha=0.9)

    plt.title(
        f'Explication SHAP — {label_profil}\n'
        f'Probabilite defaut : {proba:.1%}  |  '
        f'Expected value : {base_value:.4f}  |  '
        f'Seuil ML : {SEUIL_ML}',
        fontsize=12, fontweight='bold',
        color=PALETTE['bleu'], pad=14, loc='left'
    )
    ajouter_pied(fig)
    plt.tight_layout()
    plt.savefig(fname, dpi=150, bbox_inches='tight',
                facecolor=PALETTE['blanc'])
    plt.close()
    print(f"  OK {fname}")


# Selection des 3 profils
idx_bon    = np.where(probas_sample < 0.28)[0]
idx_defaut = np.where(probas_sample >= SEUIL_ML)[0]
idx_alerte = np.where(
    (probas_sample >= 0.40) & (probas_sample < SEUIL_ML)
)[0]

profils = []
if len(idx_bon)    > 0:
    profils.append((idx_bon[0],    'Profil Bon Payeur Solide',
                    LABEL_BON,    PALETTE['vert']))
if len(idx_defaut) > 0:
    profils.append((idx_defaut[0], 'Profil Defaut Confirme',
                    LABEL_DEFAUT, PALETTE['rouge']))
if len(idx_alerte) > 0:
    profils.append((idx_alerte[0], 'Profil Borderline Alerte',
                    LABEL_ALERTE, PALETTE['or']))

noms_fichiers = [
    'results/shap_waterfall_Bon_Payeur.png',
    'results/shap_waterfall_Defaut.png',
    'results/shap_waterfall_Borderline.png',
]

for (idx, label, statut, coul), fname in zip(profils, noms_fichiers):
    waterfall_propre(
        shap_vals[idx],
        X_sample.iloc[idx],
        probas_sample[idx],
        label, statut, coul, fname
    )

# ── PLOT 4 : FORCE PLOT GLOBAL ───────────────────────────────────
print("  -> Force plot global (population)...")

# On prend un sous-ensemble de 500 pour la lisibilite
rng2     = np.random.default_rng(7)
idx_500  = rng2.choice(RANDOM_SAMPLE, size=500, replace=False)
sv_500   = shap_vals[idx_500]
X_500    = X_sample.iloc[idx_500].reset_index(drop=True)
pr_500   = probas_sample[idx_500]
y_500    = y_sample.iloc[idx_500].reset_index(drop=True)

# Trier par probabilite ML croissante
ordre    = np.argsort(pr_500)
sv_ord   = sv_500[ordre]
pr_ord   = pr_500[ordre]
y_ord    = y_500.values[ordre]

# Top 8 features pour la lisibilite
top8_idx  = df_importance.head(8).index.tolist()
top8_feat = df_importance.head(8)['feature'].tolist()
sv_top8   = sv_ord[:, :8]

fig, axes = plt.subplots(2, 1, figsize=(16, 10),
                          gridspec_kw={'height_ratios': [3, 1]})
fig.patch.set_facecolor(PALETTE['blanc'])

ax_force = axes[0]
ax_proba = axes[1]

# ── Heatmap des contributions SHAP ──────────────────────────────
cmap_custom = mcolors.LinearSegmentedColormap.from_list(
    'abb_diverge',
    [PALETTE['vert'], PALETTE['blanc'], PALETTE['rouge']],
    N=256
)
v_max = np.abs(sv_top8).max()
im = ax_force.imshow(
    sv_top8.T,
    aspect='auto',
    cmap=cmap_custom,
    vmin=-v_max, vmax=v_max,
    interpolation='nearest'
)

ax_force.set_yticks(range(len(top8_feat)))
ax_force.set_yticklabels(top8_feat, fontsize=9)
ax_force.set_xticks([])
ax_force.set_xlabel('')
ax_force.spines['top'].set_visible(False)
ax_force.spines['right'].set_visible(False)
ax_force.spines['bottom'].set_visible(False)

# Colorbar
cbar = fig.colorbar(im, ax=ax_force, orientation='vertical',
                    fraction=0.02, pad=0.02)
cbar.set_label('Valeur SHAP', fontsize=9, color='#444444')
cbar.ax.tick_params(labelsize=8)

# Annotation rouge / vert
ax_force.text(1.035, 0.98, 'Risque+', transform=ax_force.transAxes,
              fontsize=8, color=PALETTE['rouge'], fontweight='bold',
              va='top')
ax_force.text(1.035, 0.02, 'Risque-', transform=ax_force.transAxes,
              fontsize=8, color=PALETTE['vert'], fontweight='bold',
              va='bottom')

ax_force.set_title(
    'Force Plot Global — Contributions SHAP sur 500 clients\n'
    'Clients tries par probabilite de defaut croissante  |  '
    'Al Barid Bank 2025/2026',
    fontsize=12, fontweight='bold',
    color=PALETTE['bleu'], pad=12, loc='left'
)

# ── Courbe probabilite ML en dessous ────────────────────────────
ax_proba.fill_between(range(len(pr_ord)), pr_ord,
                       alpha=0.35, color=PALETTE['bleu'])
ax_proba.plot(pr_ord, color=PALETTE['bleu'],
              linewidth=1.2, label='Proba ML')
ax_proba.axhline(SEUIL_ML, color=PALETTE['rouge'],
                  linewidth=1.0, linestyle='--',
                  label=f'Seuil {SEUIL_ML}')
ax_proba.axhline(base_value if base_value > 0 else proba_base,
                  color=PALETTE['gris'], linewidth=0.8,
                  linestyle=':', alpha=0.7,
                  label=f'Moyenne {proba_base:.1%}')

# Points defauts reels
defaut_idx_plot = np.where(y_ord == 1)[0]
ax_proba.scatter(defaut_idx_plot,
                  pr_ord[defaut_idx_plot],
                  color=PALETTE['rouge'], s=6,
                  alpha=0.5, label='Defaut reel', zorder=3)

ax_proba.set_xlim(0, len(pr_ord) - 1)
ax_proba.set_ylim(0, 1)
ax_proba.set_xlabel('Clients (tries par risque croissant)',
                     fontsize=9, color='#444444')
ax_proba.set_ylabel('Proba defaut', fontsize=9, color='#444444')
ax_proba.legend(fontsize=8, loc='upper left',
                 framealpha=0.8, ncol=4)
ax_proba.spines['top'].set_visible(False)
ax_proba.spines['right'].set_visible(False)
ax_proba.tick_params(labelsize=8)
ax_proba.grid(axis='both', alpha=0.15, linestyle='--')

# Zone refus / accord
ax_proba.axhspan(SEUIL_ML, 1.0, alpha=0.06,
                  color=PALETTE['rouge'])
ax_proba.axhspan(0, SEUIL_ML, alpha=0.04,
                  color=PALETTE['vert'])
ax_proba.text(len(pr_ord) * 0.98, SEUIL_ML + 0.02,
               'Zone DEFAUT', ha='right', fontsize=8,
               color=PALETTE['rouge'], fontweight='bold')
ax_proba.text(len(pr_ord) * 0.98, SEUIL_ML - 0.05,
               'Zone BON PAYEUR', ha='right', fontsize=8,
               color=PALETTE['vert'], fontweight='bold')

plt.subplots_adjust(hspace=0.08)
ajouter_pied(fig)
plt.savefig('results/shap_force_plot_global.png', dpi=150,
            bbox_inches='tight', facecolor=PALETTE['blanc'])
plt.close()
print("  OK results/shap_force_plot_global.png")

# ── PLOT 5 : DEPENDENCE PLOTS top 3 ─────────────────────────────
print("  -> Dependence plots (top 3)...")

top3 = df_importance['feature'].head(3).tolist()

for feat in top3:
    if feat not in X_sample.columns:
        continue
    feat_idx = list(X_sample.columns).index(feat)

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.patch.set_facecolor(PALETTE['blanc'])

    shap.dependence_plot(
        feat_idx, shap_vals, X_sample,
        show=False, ax=ax,
        alpha=0.45, dot_size=8,
    )

    style_axes(ax,
               xlabel=f"Valeur de '{feat}'",
               ylabel=f"Valeur SHAP de '{feat}'")
    ax.axhline(0, color=PALETTE['gris'],
               linewidth=0.8, linestyle='--', alpha=0.7)

    plt.title(
        f"Dependence Plot — {feat}\n"
        "Impact de la variable sur la probabilite de defaut",
        fontsize=12, fontweight='bold',
        color=PALETTE['bleu'], pad=12, loc='left'
    )
    ajouter_pied(fig)
    plt.tight_layout()

    safe = feat.replace('/', '_').replace(' ', '_')[:30]
    fname = f'results/shap_dependence_{safe}.png'
    plt.savefig(fname, dpi=150, bbox_inches='tight',
                facecolor=PALETTE['blanc'])
    plt.close()
    print(f"  OK {fname}")

# ══════════════════════════════════════════════════════════════════
# 6. COMPARAISON SHAP vs IMPORTANCE NATIVE LGBM
# ══════════════════════════════════════════════════════════════════
print("\n[6/7] Comparaison SHAP vs importance native LightGBM...")

native_imp = pd.DataFrame({
    'feature':  X_train.columns,
    'lgbm_imp': model.feature_importances_,
}).sort_values('lgbm_imp', ascending=False).head(TOP_N)

# Merge avec SHAP importance
compare = df_importance.head(TOP_N).merge(
    native_imp, on='feature', how='outer'
).fillna(0)

compare['shap_rank']  = compare['shap_mean'].rank(ascending=False)
compare['lgbm_rank']  = compare['lgbm_imp'].rank(ascending=False)
compare['rank_delta'] = (compare['shap_rank'] - compare['lgbm_rank']).abs()
compare.to_csv('results/shap_vs_lgbm_importance.csv', index=False)

fig, axes = plt.subplots(1, 2, figsize=(16, 7))
fig.patch.set_facecolor(PALETTE['blanc'])
fig.suptitle(
    'Comparaison : Importance SHAP vs Importance Native LightGBM\n'
    'Al Barid Bank 2025/2026',
    fontsize=13, fontweight='bold', color=PALETTE['bleu'], y=1.01
)

# SHAP
top_shap = df_importance.head(15)
axes[0].barh(range(len(top_shap)), top_shap['shap_mean'],
              color=PALETTE['bleu'], alpha=0.85, height=0.65)
axes[0].set_yticks(range(len(top_shap)))
axes[0].set_yticklabels(top_shap['feature'], fontsize=8)
axes[0].invert_yaxis()
style_axes(axes[0], xlabel='|SHAP| moyen')
axes[0].set_title('Importance SHAP', fontsize=11,
                   color=PALETTE['bleu'], fontweight='bold')

# LightGBM natif
top_lgbm = native_imp.head(15)
axes[1].barh(range(len(top_lgbm)), top_lgbm['lgbm_imp'],
              color=PALETTE['or'], alpha=0.85, height=0.65)
axes[1].set_yticks(range(len(top_lgbm)))
axes[1].set_yticklabels(top_lgbm['feature'], fontsize=8)
axes[1].invert_yaxis()
style_axes(axes[1], xlabel='Importance LightGBM native (gain)')
axes[1].set_title('Importance LightGBM native', fontsize=11,
                   color='#7D5A00', fontweight='bold')

ajouter_pied(fig)
plt.tight_layout()
plt.savefig('results/shap_vs_lgbm_comparison.png', dpi=150,
            bbox_inches='tight', facecolor=PALETTE['blanc'])
plt.close()
print("  OK results/shap_vs_lgbm_comparison.png")

# ══════════════════════════════════════════════════════════════════
# 7. SYNTHESE CONSOLE
# ══════════════════════════════════════════════════════════════════
print("\n[7/7] Synthese finale...")
print("=" * 60)
print("SHAP — SYNTHESE")
print("=" * 60)

print(f"\nTop 10 variables par importance SHAP :")
print(f"  {'Rang':<5} {'Feature':<35} {'SHAP moyen':>12}")
print(f"  {'─'*55}")
for i, row in df_importance.head(10).iterrows():
    print(f"  {i+1:<5} {row['feature']:<35} {row['shap_mean']:>12.4f}")

print(f"\nExpected value  : {base_value:.4f}")
print(f"Proba moyenne   : {proba_base:.2%}")
print(f"Seuil ML        : {SEUIL_ML}")

print(f"\nFichiers generes :")
fichiers = [
    'results/shap_summary_plot.png',
    'results/shap_bar_plot.png',
    'results/shap_waterfall_Bon_Payeur.png',
    'results/shap_waterfall_Defaut.png',
    'results/shap_waterfall_Borderline.png',
    'results/shap_force_plot_global.png',
    'results/shap_dependence_EXT_SOURCE_MEAN.png',
    'results/shap_vs_lgbm_comparison.png',
    'results/shap_values.csv',
    'results/shap_importance.csv',
    'results/shap_vs_lgbm_importance.csv',
]
for f in fichiers:
    statut = 'OK' if os.path.exists(f) else 'MANQUANT'
    print(f"  [{statut:^8}] {f}")

