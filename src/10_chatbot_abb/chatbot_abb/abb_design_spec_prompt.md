# PROMPT COMPLET POUR UN AUTRE LLM
## « Refais à l'identique le design Al Barid Bank — Plateforme IA Scoring Crédit »

Copie/colle TOUT ce qui suit à un autre LLM. Il aura assez de détails (couleurs exactes, tailles en pixels, ombres, paddings, polices, animations, structure, copy) pour reproduire **page d'accueil** + **page de résultat** à l'identique, en HTML/CSS ou React/Tailwind.

---

## 0. CONTEXTE GÉNÉRAL

Tu construis une plateforme bancaire fictive **« Al Barid Bank — Plateforme IA Scoring Crédit »** (Maroc).
Deux pages :
1. **Accueil** : hero + 2 grandes cartes de choix (Déjà client / Nouveau client) + bandeau de confiance.
2. **Résultat** : dashboard de scoring crédit (bannière décision, KPIs, jauge, SHAP, pipeline, raisons, suggestions).

Style global : **luxe bancaire marocain**, palette or/crème/brun foncé, typographie **serif éditoriale** (Fraunces) + **sans-serif** (Inter) + **mono** (JetBrains Mono) + **arabe** (Noto Naskh Arabic). Effet « glass », ornements arabesques discrets, animations subtiles.

---

## 1. TOKENS DE DESIGN (à mettre dans `:root`)

```css
:root{
  /* Palette ABB */
  --navbar:#3A2700;
  --navbar-2:#5A3D08;
  --gold:#C9A020;
  --gold-2:#E8C94A;
  --gold-3:#F5E7B0;
  --gold-tint:#FFF3C4;
  --yellow:#F5C800;
  --cream:#FBF6E9;
  --cream-2:#FFFCF2;
  --ink:#1A1200;
  --ink-soft:#7A5E0E;
  --ink-mute:#A8895A;
  --green:#1A6B3C;
  --green-2:#2EA05A;
  --red:#8B1A1A;
  --red-2:#C0392B;

  /* Lignes & verre */
  --line:rgba(201,160,32,0.22);
  --line-strong:rgba(201,160,32,0.45);
  --glass:rgba(255,253,244,0.72);

  /* Ombres */
  --shadow-sm:0 1px 2px rgba(58,39,0,0.04), 0 2px 8px rgba(201,160,32,0.06);
  --shadow-md:0 4px 16px rgba(58,39,0,0.06), 0 10px 30px rgba(201,160,32,0.08);
  --shadow-lg:0 20px 60px rgba(58,39,0,0.18), 0 6px 20px rgba(201,160,32,0.12);

  /* Dégradés */
  --grad-gold:linear-gradient(135deg,#E8C94A 0%, #C9A020 50%, #8B6D00 100%);
  --grad-dark:linear-gradient(135deg,#3A2700 0%, #5A3D08 60%, #2A1B00 100%);
  --grad-red:linear-gradient(135deg,#C0392B 0%, #8B1A1A 100%);
  --grad-green:linear-gradient(135deg,#2EA05A 0%, #1A6B3C 100%);
}
```

## 2. POLICES (Google Fonts, à charger dans `<head>`)

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Noto+Naskh+Arabic:wght@400;500;700&display=swap" rel="stylesheet">
```

Usage :
- `Inter` 13.5px : corps de texte par défaut.
- `Fraunces` : tous les titres (h1/h2/scores). Italique pour les accents (`<em>`).
- `JetBrains Mono` : tous les chiffres (KPI, scores, IDs dossier, légendes graphiques).
- `Noto Naskh Arabic` : seulement pour le mot arabe « بريد بنك » à droite du logo.

## 3. RÉGLAGES BODY GLOBAUX

```css
*{box-sizing:border-box;margin:0;padding:0}
html,body{
  background:var(--cream);
  color:var(--ink);
  font-family:'Inter',sans-serif;
  font-size:13.5px;
  line-height:1.55;
  -webkit-font-smoothing:antialiased;
}
body{
  background:
    radial-gradient(1200px 600px at 85% -10%, rgba(245,200,0,0.10), transparent 60%),
    radial-gradient(900px 500px at -10% 20%, rgba(201,160,32,0.10), transparent 55%),
    radial-gradient(700px 500px at 50% 100%, rgba(139,109,0,0.05), transparent 60%),
    var(--cream);
  min-height:100vh; position:relative; overflow-x:hidden;
}
/* Grain texture sur tout le body */
body::before{
  content:''; position:fixed; inset:0; pointer-events:none; z-index:1;
  opacity:0.35; mix-blend-mode:multiply;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.55  0 0 0 0 0.42  0 0 0 0 0.08  0 0 0 0.07 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
}
.mono{font-family:'JetBrains Mono',monospace;font-feature-settings:"tnum","ss01"}
.display{font-family:'Fraunces',serif;font-feature-settings:"ss01","ss02"}
:focus-visible{outline:2px solid var(--gold);outline-offset:2px;border-radius:6px}
a{color:inherit;text-decoration:none}
button{cursor:pointer;border:none;background:none;font-family:inherit;color:inherit}
```

---

## 4. NAVBAR (commune aux deux pages)

- `position:sticky; top:0; z-index:100; height:64px`
- Background `var(--grad-dark)`, texte blanc, padding horizontal `36px`
- `border-bottom:1px solid rgba(201,160,32,0.35)`
- Box-shadow : `inset 0 1px 0 rgba(245,231,176,0.08), 0 8px 30px rgba(58,39,0,0.25)`
- Ligne or sous la navbar : pseudo `::after` `height:1px; background:linear-gradient(90deg,transparent,rgba(232,201,74,0.55),transparent)`

**Structure (gauche → centre → droite) :**

GAUCHE (`.brand`) :
- carré 36×36, `border-radius:10px`, `background:var(--grad-gold)`, contient lettre `ع` ou logo, couleur `#3A2700`, Fraunces 18px bold, `box-shadow:0 4px 14px rgba(232,201,74,0.45), inset 0 1px 0 rgba(255,255,255,0.4)`
- 2 lignes texte : « Al Barid Bank » (Fraunces 16px 600) / « ESPACE CLIENT » (10px, letter-spacing 0.18em, uppercase, color `#E8C94A`)
- mot arabe « بريد بنك » 15px or, séparé par `border-left:1px solid rgba(232,201,74,0.3); padding-left:14px`

CENTRE (`.nav-center`) : pilule avec liens
- `background:rgba(0,0,0,0.25); border:1px solid rgba(232,201,74,0.18); border-radius:999px; padding:4px`
- Liens 12px 500, padding `7px 14px`, color `rgba(255,253,244,0.65)`
- Lien actif : `background:var(--grad-gold); color:#3A2700; font-weight:600; box-shadow:0 2px 10px rgba(232,201,74,0.35)`
- Liens : Accueil · Simulation · Mon espace · Aide

DROITE :
- `.agent` pilule : avatar 28px rond gold-grad lettres « KE », nom 12px blanc, rôle 10px or
- `.nav-cta` (bouton ✦ IA + ABB) : `background:var(--yellow); color:var(--ink); padding:9px 18px; border-radius:999px; font-size:12.5px; font-weight:600; box-shadow:0 4px 14px rgba(245,200,0,0.35), inset 0 1px 0 rgba(255,255,255,0.5)`

---

## 5. PAGE D'ACCUEIL — STRUCTURE EXACTE

Container principal : `max-width:1380px; margin:0 auto; padding:48px 36px 96px; position:relative; z-index:10`

### 5.1 Décor de fond (absolute, derrière le contenu)
- Deux blobs circulaires flous (480px et 560px) en `radial-gradient(rgba(232,201,74,0.55), transparent 70%)`, animation `drift` 14s
- Deux ornements SVG arabesques opacity 0.07–0.08 (cercles concentriques à droite, losanges rotés à gauche)

### 5.2 Top row (eyebrow + sélecteur de langue)
- Flex `justify-between`, margin-bottom 40px
- **Eyebrow** gauche : trait or 24×1px + « AL BARID BANK — 🔒 SÉCURISÉ » en 10.5px 600 uppercase letter-spacing 0.22em color `var(--ink-soft)`
- **Lang pill** droite : 4 boutons (🇫🇷 FR · 🇸🇦 AR · 🇬🇧 EN · 🇲🇦 DRJ)
  - container `height:42px; padding:4px; border-radius:999px; background:rgba(255,253,244,0.7); backdrop-filter:blur(12px); border:1px solid var(--line-strong); box-shadow:var(--shadow-sm)`
  - chaque bouton 68×34px, 11px 600, letter-spacing 0.12em
  - indicateur animé (`position:absolute`, `background:var(--grad-gold)`, `transition:left 320ms cubic-bezier(.6,.2,.2,1)`) qui glisse derrière l'option active, `box-shadow:0 4px 14px rgba(201,160,32,0.4), inset 0 1px 0 rgba(255,255,255,0.45)`

### 5.3 Hero centré
- Conteneur `max-width:64rem`, `text-align:center`
- **H1** Fraunces `font-weight:500`, `font-size:clamp(40px, 6vw, 76px)`, `line-height:1.05`, `letter-spacing:-0.02em`, color `var(--ink)`
- Texte : « Plateforme **d'Éligibilité** au Crédit \n & Scoring **IA** » — les mots « d'Éligibilité » et « IA » utilisent la classe `.shimmer-text` (gradient or animé)
- Sous-titre 15px color `var(--ink-soft)`, max-width 42rem, mt-6 : « Réponse instantanée · Modèle LightGBM v3.2 · Notation officielle Al Barid Bank conforme Bank Al-Maghrib. »

**Classe shimmer :**
```css
.shimmer-text{
  background:linear-gradient(90deg,#8B6D00 0%,#C9A020 25%,#F5E7B0 50%,#C9A020 75%,#8B6D00 100%);
  background-size:200% 100%;
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent;
  animation:shimmer 6s linear infinite;
}
@keyframes shimmer{0%{background-position:-200% 0}100%{background-position:200% 0}}
```

### 5.4 Pilules de confiance (sous le hero)
4 pilules en flex-wrap centrées, gap 12px, mt-32px :
- « 🔒 Sécurisé · TLS 1.3 », « ✦ IA + ABB · LightGBM », « ⚡ Réponse instantanée », « 🛡 Conforme BAM »
- Style : `padding:8px 16px; border-radius:999px; background:rgba(255,253,244,0.7); backdrop-filter:blur(10px); font-size:12px; font-weight:600; color:var(--ink-soft)`
- Bordure dégradée or via classe `.gold-edge` (technique mask) :

```css
.gold-edge{position:relative}
.gold-edge::before{
  content:''; position:absolute; inset:0; border-radius:inherit; padding:1px;
  background:linear-gradient(135deg, rgba(232,201,74,0.7), rgba(201,160,32,0.15) 40%, rgba(232,201,74,0.6));
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite:xor; mask-composite:exclude; pointer-events:none;
}
```

### 5.5 Diviseur ornemental
- `max-width:28rem; margin:56px auto; display:flex; align-items:center; gap:16px`
- 2 lignes or `height:1px; background:linear-gradient(90deg,transparent,var(--gold),transparent); flex:1`
- Au centre : étoile à 4 branches SVG 22×22, stroke `var(--gold)` 1.4

### 5.6 Deux grandes cartes (grid 2 colonnes, gap 28px)

**Carte A — « Déjà client » (claire / glass)**
- `border-radius:28px; padding:36px; background:var(--glass); backdrop-filter:blur(14px); border:1px solid var(--line)`
- box-shadow `0 1px 2px rgba(58,39,0,0.04), 0 20px 50px -20px rgba(201,160,32,0.18)`
- Hover : `translateY(-6px)`, box-shadow `0 30px 70px -20px rgba(58,39,0,0.35)`, transition 500ms
- Coin haut-droit : blob radial `rgba(232,201,74,0.45)` 256×256
- Numéro « 01 » Fraunces 64px font-weight 300 opacity 0.10 en haut droite, color `var(--navbar)`
- **Médaillon icône** : carré 80×80 `border-radius:16px; background:var(--grad-dark)`, contient SVG silhouette utilisateur (stroke `#E8C94A` 1.8), animation `float` 6s + `pulse-ring`
- Eyebrow « ESPACE AUTHENTIFIÉ » identique au hero
- Titre Fraunces 34px 600 « Déjà client »
- Description 14px `var(--ink-soft)` : « Accédez à votre espace ABB avec votre numéro client. Historique de scoring, dossiers en cours et recours conseiller. »
- Grille 2×2 de mini-cellules : `rounded-xl border var(--line) bg-white/50 padding 10px 12px`
  - clé 9.5px uppercase letter-spacing 0.16em + valeur 12.5px 600
  - Contenu : Historique/Tous vos scores · Suivi/Dossiers en cours · Pièces/Justificatifs sécurisés · Conseiller/Recours direct
- Bouton bas plein-large `.btn-ghost` : « Accéder à mon espace → » (flèche translate-x au hover)
- Strip or 3px en bas (`background:var(--grad-gold)`)

**Carte B — « Nouveau client » (sombre / featured)**
- Même rayon/padding, mais `background:var(--grad-dark); color:#fff; border:1px solid rgba(232,201,74,0.25)`
- Box-shadow `0 20px 50px -20px rgba(58,39,0,0.4), 0 4px 16px rgba(201,160,32,0.15)`
- **Ruban « ✦ RECOMMANDÉ »** absolute top-right `background:var(--grad-gold); color:#3A2700; 10px 700 uppercase letter-spacing 0.18em; padding 4px 12px; rounded-full; shadow 0 4px 14px rgba(232,201,74,0.5)`
- Glow radial en bas-gauche `rgba(245,200,0,0.25)` 420px
- Numéro « 02 » 64px color `rgba(232,201,74,0.18)` haut-gauche
- Médaillon icône 80×80 : `background:var(--grad-gold)` avec **étoile sparkle** SVG (path : `M12 2 L14 9 L22 10 L17 15 L18 22 L12 18 L6 22 L7 15 L2 10 L10 9 Z`) stroke `#3A2700`. Float anim delay 1s.
- Eyebrow gold `#E8C94A` : « SIMULATION LIBRE · SANS INSCRIPTION »
- Titre Fraunces 34px 600 blanc « Nouveau client »
- Description 14px `rgba(255,243,196,0.85)` : « Simulez votre crédit et découvrez votre éligibilité en quelques secondes — réponse instantanée par notre moteur IA. »
- Grille 3 cellules `background:rgba(255,255,255,0.06); border:1px solid rgba(232,201,74,0.18)` :
  - Réponse → « < 5 s » (#E8C94A)
  - Précision → « AUC 0.87 » (#5BC78A)
  - Coût → « Gratuit » (#FFF3C4)
- Bouton plein-large gold-grad : « Commencer la simulation → » `padding 14px 24px; box-shadow:0 10px 28px rgba(232,201,74,0.45), inset 0 1px 0 rgba(255,255,255,0.5)`
- Liseré or fin en haut : `height:2px; background:linear-gradient(90deg,transparent,#E8C94A,transparent)`

### 5.7 Bandeau métriques (4 colonnes)
- mt-64px, glass-card `border-radius:24px`, padding `28px 32px`
- 4 cellules séparées par `border-left:1px solid var(--line)` (sauf 1re)
  - clé 10.5px uppercase 0.18em
  - valeur Fraunces 34px 500, `letter-spacing:-0.02em`
  - sub mono 11px `var(--ink-mute)`
- Données : 43 218 / depuis 2024 · 0.87 / AUC LightGBM · < 5s / moyenne · BAM / Loi 09-08
- Liseré or en bas

### 5.8 Footer micro-strip
- 11px `var(--ink-mute)`, flex-between
- Gauche : « 🛡 Conforme Bank Al-Maghrib · Loi 09-08 » + « 🔒 Chiffrement TLS 1.3 · Audit ANRT »
- Droite : « © 2026 · Al Barid Bank · v3.2 » en mono

### 5.9 Animations utilisées
```css
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
.fade-up{animation:fadeUp 700ms cubic-bezier(.2,.7,.2,1) both}

@keyframes floatY{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}
.float{animation:floatY 6s ease-in-out infinite}

@keyframes pulseRing{
  0%{box-shadow:0 0 0 0 rgba(201,160,32,0.45)}
  70%{box-shadow:0 0 0 18px rgba(201,160,32,0)}
  100%{box-shadow:0 0 0 0 rgba(201,160,32,0)}
}
.pulse-ring{animation:pulseRing 2.4s ease-out infinite}

@keyframes drift{0%{transform:translate(0,0)}50%{transform:translate(20px,-15px)}100%{transform:translate(0,0)}}
.drift{animation:drift 14s ease-in-out infinite}
```
Délais staggered : top-row 0ms, hero 120ms, cartes 260ms, métriques 400ms.

---

## 6. PAGE DE RÉSULTAT — STRUCTURE EXACTE

Container : `max-width:1380px; margin:0 auto; padding:24px 36px 96px; position:relative; z-index:2`

### 6.1 Hero bar (au-dessus du container)
- `padding:28px 36px 0; display:flex; justify-between; gap:32px; flex-wrap:wrap`
- Gauche : eyebrow « DÉCISION DE CRÉDIT · ABB-2025-04821 », H1 Fraunces 34px `font-weight:500` « Résultat de simulation — *votre dossier* » (`<em>` en gradient or)
- Droite : même pilule de langue qu'à l'accueil

### 6.2 Bannière décision (refus en rouge)
```
margin:18px 0 28px; border-radius:18px; padding:22px 28px;
background:var(--grad-red); color:#fff;
box-shadow:0 20px 50px -10px rgba(139,26,26,0.45), inset 0 1px 0 rgba(255,255,255,0.12);
animation:fadeUp 500ms cubic-bezier(.2,.7,.2,1);
overflow:hidden;
```
- Pseudo `::before` glow radial `rgba(255,255,255,0.10)` à droite
- Pseudo `::after` : bande verticale 4px à gauche `linear-gradient(180deg,#FCD9D5,#FCD9D5 50%,transparent)`
- À gauche : carré 44×44 `border-radius:12px; background:rgba(255,255,255,0.16); backdrop-filter:blur(4px)` avec icône ✕ (SVG line 22×22)
- Corps : tag « ● DÉCISION AUTOMATISÉE » 10px 600 uppercase 0.2em background `rgba(0,0,0,0.18) padding 4px 10px border-radius 999px`, titre Fraunces 24px 600 « Critères réglementaires non remplis », sub 13px opacity 0.92 (mention score 38/100, p-défaut 43.1%)
- Actions (3 boutons) : `font-size:12px 600; padding:8px 14px; border-radius:8px; background:rgba(255,255,255,0.15); border:1px solid rgba(255,255,255,0.22)` — variante `.solid` : `background:#fff; color:var(--red)`
- Bloc meta à droite : `border-left:1px solid rgba(255,255,255,0.18); padding-left:20px`, libellés 10px 0.16em uppercase + valeurs mono 14px (Dossier `ABB-2025-04821`, Décision `24 mai 2026 · 14:32`)

### 6.3 Grille KPI (4 colonnes, gap 16px, mb 24px)
Chaque carte `.kpi` :
- `background:var(--glass); backdrop-filter:blur(10px); border:1px solid var(--line); border-radius:16px; padding:20px 20px 22px; box-shadow:var(--shadow-sm); overflow:hidden; position:relative`
- Liseré or en haut (`::before` 1px linear-gradient)
- Strip 3px en bas changeant selon état : `.ok` vert / `.warn` orange / `.bad` rouge / défaut or
- Animation entrée : `opacity:0; transform:translateY(8px)` → `kpiIn` 600ms cubic-bezier(.2,.7,.2,1), delays 60/140/220/300ms
- Hover : `translateY(-3px); box-shadow:var(--shadow-md); border-color:var(--line-strong)`
- Top row : label 10.5px 600 uppercase 0.18em + icône 30×30 `border-radius:9px; background:var(--gold-tint); color:var(--ink-soft)` (svg 16×16)
- Valeur Fraunces 34px 500 `letter-spacing:-0.02em` + unité Inter 13px `var(--ink-soft)`
- Hint 12px avec pill colorée (`pill-ok` vert, `pill-warn` orange, `pill-bad` rouge — `padding:3px 8px; border-radius:999px; font-size:10.5px 600`)
- Sparkline SVG 200×34 stroke-width 1.5 + fill 12% opacity en zone bas

Les 4 KPI à reproduire :
1. **Montant demandé** : 500 000 MAD (warn) — pill « ● Crédit immobilier » + « Apport 18% »
2. **Durée du crédit** : 240 mois (bad) — pill « ▲ Âge fin 65 ans » + « Plafond 60 »
3. **Mensualité estimée** : 2 083 MAD (ok) — pill « ▼ Taux 4.25% » + « Nominal annuel »
4. **Taux d'endettement** : 41.7% (bad) — pill « ▲ +1.7pt » + « Plafond ABB 40% »

### 6.4 Grille principale (`.main-grid` 380px + 1fr, gap 20px)

**Carte Gauche — Jauge Score ABB**
- Classe `.card.gauge-card` : `background:linear-gradient(180deg,rgba(255,253,244,0.85),rgba(255,243,196,0.35)); border:1px solid var(--line-strong); border-radius:18px; padding:24px`
- Header : h2 Fraunces 18px 600 « ● Score ABB » + badge live « LightGBM v3.2 »
- Jauge SVG 280×280 (arc 3/4) :
  - track : `circle r=118 stroke-width=18 stroke=url(#trackGrad)` (gradient pastel rouge→or→vert)
  - arc valeur : `stroke=url(#arcGrad)` rouge `#C0392B → #8B1A1A`, `filter:drop-shadow(0 4px 12px rgba(192,57,43,0.35))`
  - `stroke-dasharray` calculé sur circonférence ; animation de remplissage au mount
  - svg rotation `transform:rotate(135deg)` (jauge ouverte en bas)
  - tick marks gris 1.5
- Centre absolute : lab-top « SCORE RISQUE » 10px 0.22em, score Fraunces **72px** font-weight 500 avec `background:linear-gradient(180deg,#C0392B,#8B1A1A); -webkit-background-clip:text; -webkit-text-fill-color:transparent`, « / 100 » mono 13px, verdict « REFUSÉ » pill 11px 700 0.16em `background:rgba(192,57,43,0.10); color:var(--red-2); border:1px solid rgba(192,57,43,0.22); padding:4px 12px; border-radius:999px`
- Gauge-meta (grid 3) : 3 cellules `background:rgba(255,255,255,0.55); border:1px solid var(--line); border-radius:10px; padding:10px 8px; text-align:center` — Score ML `0.29` / P(défaut) `43.1%` (rouge) / Seuil `0.50` (or)
- Seuil-bar (track 8px) : gradient rouge→or→vert avec deux ticks noirs aux positions 35% et 65%, et un marqueur « me » 14×24px avec bulle de valeur « 38 » au-dessus. Légende mono « 0 — refus … 100 — accord ».

**Carte Droite — SHAP top 5**
- Header h2 « ● Facteurs décisifs du modèle » + badge « SHAP · top 5 »
- Profile bar : avatar 54×54 `border-radius:14px; background:var(--grad-dark); color:var(--gold-2); font-family:Fraunces 20px 600` (initiales `KE`), nom Fraunces 18px 600 « Karim El Amrani », id mono 11px `var(--ink-soft)` « CIN · BK472819 · Casablanca », à droite stat « Revenu net / 4 990 MAD »
- Profile grid 4 items (Âge 45 fin 65 / Ancienneté 0.5 an CDI / Charges fixes 1 250 MAD / Score interne B− 4 ans)
- 5 lignes SHAP `.shap-row` (grid `170px 1fr 78px` gap 14px) :
  - colonne nom : label 13px 500 + small 10.5px sous-titre
  - colonne track : `height:38px; background:linear-gradient(180deg,#FAF3DC,#FFF8E1); border-radius:8px; border:1px solid var(--line); position:relative`
  - axe central vertical `width:1px background:rgba(74,50,0,0.30)`
  - fill `.pos` part de gauche=50% vers droite (gradient or `#C9A020→#E8C94A`), `.neg` part de droite=50% vers gauche (gradient rouge `#C0392B→#E36A5F`)
  - animation `fillBar 900ms cubic-bezier(.3,.7,.2,1)` qui anime `width` jusqu'à `var(--w)`
  - valeur mono 11px blanche dans la barre (gauche pour pos, droite pour neg)
  - colonne valeur droite : mono 13px 600 colorée
- Données (5 features) :
  1. Taux endettement (41.7% vs 40%) — `−0.418` neg `w:44%`
  2. Revenu mensuel (4 990 MAD net) — `−0.352` `w:37%`
  3. Historique crédit (1 incident/24m) — `−0.211` `w:23%`
  4. Ancienneté emploi (0.5 an) — `−0.189` `w:20%`
  5. Durée demandée (240m) — `+0.087` pos `w:10%`
- Légende : deux items dashed-top `border-top:1px dashed var(--line)` avec petits carrés gradient rouge / gradient or

### 6.5 Grille secondaire (`grid-template-columns:1fr 1.4fr`)

**Carte gauche — Distribution portefeuille**
- Header « ● Distribution portefeuille » + badge « 43 218 dossiers »
- Histogramme 30 barres verticales animées (heights pseudo-aléatoires), couleurs zonées :
  - 0–35% : rouge dégradé `#C0392B → #E36A5F`
  - 35–65% : or `#C9A020 → #E8C94A`
  - 65–100% : vert `#2EA05A → #5BC78A`
- Axe sous : 0/25/50/75/100 mono 10px
- Légende zones : 3 pills « Refus < 35 » (rouge) · « Étude 35–65 » (or) · « Accord ≥ 65 » (vert)

**Carte droite — Pipeline décisionnel** (5 étapes horizontales)
- Header « ● Pipeline décisionnel » + badge live « Traçabilité IA »
- Flex space-between, chaque `.pl-step` :
  - cercle 48×48 `border:2px solid var(--line); background:var(--cream-2); color:var(--ink-soft)` (svg 20×20)
  - variante `.gold` : `background:var(--grad-gold); color:#3A2700; border-color:transparent; box-shadow:0 6px 18px rgba(232,201,74,0.4)`
  - variante `.red` (dernière) : `background:var(--grad-red); color:#fff; box-shadow:0 6px 18px rgba(192,57,43,0.4)`
  - titre 12.5px 600
  - sub mono 11px `var(--ink-soft)`
  - meta 10.5px `var(--ink-mute)`
- Lignes pointillées entre étapes : pseudo-element ou hr 1px `border-top:1px dashed var(--line)`
- Étapes : Données client (17 variables) · Pré-traitement (Encoding · Scaling) · Modèle LightGBM (AUC 0.87 · F1 0.81) · Explication SHAP · Décision ABB (REFUSÉ rouge)

### 6.6 Deux colonnes — Raisons & Suggestions (`.twocol` grid 1fr 1fr gap 20px)

**Carte « Raisons du refus »**
- Header h2 « ● Raisons du refus » (dot rouge avec pulse `0 0 0 4px rgba(192,57,43,0.18)`) + badge `background:#FCDED5; color:var(--red-2); border:1px solid rgba(192,57,43,0.25)` « 3 critères »
- 3 items `.reason` : flex gap 14px, icône ⚠ 20×20 dans cercle rouge clair (`background:rgba(192,57,43,0.10); color:var(--red-2); border-radius:10px; padding:8px`)
  - texte 13px (gras pour la valeur clé) + `.delta` 11.5px mono `color:var(--red-2)`
- Données : 1) Âge fin de crédit 65 ans (▲+5 ans) · 2) Taux d'endettement 41.7% (▲+1.7 pt) · 3) Ancienneté emploi 0.5 an (▼−6 mois)

**Carte « Suggestions d'amélioration »**
- Dot vert pulse `rgba(46,160,90,0.18)`, badge vert clair « 3 actions »
- 3 items `.sugg` : icône ✔ dans cercle vert clair, texte + delta `<strong style="color:var(--green)">+X pts</strong>`
- Données : 1) Réduire durée à 180 mois (+12 pts) · 2) Attendre 6 mois ancienneté (+8 pts) · 3) Réduire montant à 420 000 MAD (38.0% endettement)

### 6.7 Bande footer de conformité
- `.foot-strip` : flex-between, padding 20px 28px, `border-radius:14px; background:var(--cream-2); border:1px solid var(--line); margin-top:24px`
- Items 11px `var(--ink-soft)` : 🛡 « Conforme Bank Al-Maghrib · Loi 09-08 » / 🔒 « Chiffrement TLS 1.3 · Audit ANRT » / « Modèle audité — fairness < 2% » / mono « ABB-IA · v3.2 »

---

## 7. ANIMATIONS COMMUNES À DÉFINIR

```css
@keyframes pulseDot{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(1.6);opacity:0.4}}
@keyframes fillBar{from{width:0}to{width:var(--w)}}
@keyframes kpiIn{to{opacity:1;transform:translateY(0)}}
```

Badge `.badge.live::before` : petit cercle 5×5 vert avec `animation:pulseDot 1.6s infinite`.

---

## 8. RESPONSIVE (breakpoints)
- ≥ 1024px : layout exact ci-dessus.
- 768–1023px : `.kpi-grid` passe en 2 colonnes, `.main-grid` en 1 colonne (carte jauge au-dessus), bannière `flex-wrap`, lang pill reste pleine.
- < 768px : tout en 1 colonne, navbar : centre caché, agent caché ; padding container 16px ; H1 réduit (`clamp` gère ça).

---

## 9. CHECKLIST QUALITÉ (à valider avant livraison)
- [ ] Toutes les couleurs proviennent des CSS variables.
- [ ] Polices Fraunces / Inter / JetBrains Mono / Noto Naskh Arabic chargées.
- [ ] Tous les chiffres en `JetBrains Mono`.
- [ ] Texte d'écran lisible (contraste AA min) en mode clair.
- [ ] Animations `fadeUp` staggered + `pulse-ring` + `float` actives.
- [ ] Grain `body::before` présent, opacity 0.35.
- [ ] Glow radials dans `body` + 2 blobs animés sur le hero.
- [ ] Carte « Nouveau client » a un fond sombre + ruban « ✦ RECOMMANDÉ » or.
- [ ] Bordures or subtiles 1px via `.gold-edge` ou border `var(--line)`.
- [ ] Pas de purple, pas d'ombres bleues, pas de couleurs hors palette.

---

## 10. RENDU ATTENDU
- Sensation : **luxe bancaire éditorial**, comme une revue financière haut-de-gamme + dashboard IA.
- Palette dominante : crème + or + brun foncé. Rouge réservé à la décision refusée. Vert réservé aux suggestions/positifs.
- Tout doit donner l'impression d'avoir été **patiemment travaillé** : ombres douces, dégradés subtils, animations discrètes, ornements arabesques. Aucun élément clinquant ou plat.

FIN DU PROMPT.
