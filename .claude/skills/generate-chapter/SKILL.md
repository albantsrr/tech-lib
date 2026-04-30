---
name: generate-chapter
description: Restitue proprement un chapitre depuis le XHTML nettoyé vers un HTML5 propre. Gère les images et supprime les exercices résiduels.
---

# Generate Chapter

## Overview

Ce skill **restitue** un chapitre depuis le XHTML source. Le script nettoie le XHTML et embarque les URLs des images directement dans le fichier — Claude n'a qu'un seul fichier à lire.

---

## Workflow

```
/generate-chapter <book-slug> <chapter-num> <xhtml-source>
```

### Step 1 — Nettoyer et préparer

```bash
source brainer_venv/bin/activate
python .claude/skills/generate-chapter/scripts/generate_chapter.py <book-slug> <chapter-num> <xhtml-source>
```

Produit dans `temp/` :
- `chapter_{slug}_ch{N:02d}_cleaned.xhtml` — XHTML nettoyé, avec les `src` des images déjà résolus en `/api/images/...`

### Step 2 — Restituer le HTML (sous-agent isolé)

Invoquer l'outil **Agent** avec `subagent_type="Snipper"`. **Ne rien faire dans la conversation principale** — tout le travail est délégué. Substituer `{slug}` et `{N:02d}` par les valeurs réelles avant d'invoquer.

**Prompt à passer à l'Agent (verbatim, chemins substitués) :**

```
Tu transformes du XHTML EPUB nettoyé en HTML5 propre pour Brainer.

CHEMINS (absolus) :
- Source : /home/teissier/tech-lib/temp/chapter_{slug}_ch{N:02d}_cleaned.xhtml
- Sortie : /home/teissier/tech-lib/temp/chapter_{slug}_ch{N:02d}_output.html

RÈGLES DE RESTITUTION :

Structure HTML5
- Titres : conserver la hiérarchie exacte (h1/h2/h3/h4)
- Paragraphes : <p> sans attributs
- Listes : <ul>/<ol><li>, conserver type, supprimer attributs
- Tableaux : <table><thead><tbody><tr><th><td>, conserver colspan/rowspan uniquement
- Emphase : <em> italique, <strong> gras

Blocs de code — pattern XHTML d'entrée :
  <figcaption><span>Bloc de code 2.1 :</span><span>Python</span></figcaption>
  <div><span>code ici</span></div>
→ Produire :
  <pre><code class="language-python">code ici</code></pre>
Langages autorisés : python, c, bash, javascript, java, assembly. Sinon <pre><code> sans classe.
Supprimer la figcaption du bloc de code (ce n'est pas une légende de figure).

Images — 3 cas selon l'alt (2e span de figcaption, ou attribut alt direct) :

Cas 1 — FORMULE : alt contient \ (LaTeX : \frac, \vec…), expression symbolique courte sans verbe.
→ <figure><div class="math-block">LaTeX ici</div><figcaption>Figure N : texte plat</figcaption></figure>
→ Img orpheline : <span class="math-inline">LaTeX</span>

Cas 2 — TEXTE/CITATION : alt est une phrase complète qui EST le contenu (définition, citation).
→ <blockquote><p>texte</p></blockquote> ou <p>texte</p>

Cas 3 — IMAGE RÉELLE (défaut) : alt vide, "PIC", ou description visuelle du contenu.
→ <figure><img src="..." alt="description"/><figcaption>Figure N : description.</figcaption></figure>

Règles communes images :
- Supprimer le <p> wrapper autour de <img> dans <figure>
- src déjà résolu — ne pas modifier
- figcaption = concaténation des spans en texte plat
- Si data-missing="true" et pas de formule détectable : <!-- image manquante : nom.jpg -->
- Ne jamais lire les fichiers image

Nettoyage résiduel :
- Supprimer tous les attributs class, style, id résiduels
- Unwrap les <span> sans attributs (conserver leur contenu)
- Supprimer toute section résiduelle d'exercices (heading "Practice", "Exercice", "Réponse"…)
- Tiret cadratin (—) : remplacer par : dans les titres, , dans le texte courant

Interdits :
- Ne pas modifier le texte
- Ne pas ajouter <section> ou <article>
- Ne pas inventer de contenu absent du XHTML source

IMPÉRATIF : Travaille en silence total. Aucune narration, aucun commentaire intermédiaire.
Lire → transformer → écrire. Retourner uniquement : "Done: N lignes écrites, M images traitées."
```

### Step 3 — Publier

```bash
source brainer_venv/bin/activate
python .claude/skills/generate-chapter/scripts/generate_chapter.py <book-slug> <chapter-num> --push
```

---

## Règles de restitution (référence — embarquées dans le prompt Agent ci-dessus)

### Structure HTML5 générale
- Titres : conserver la hiérarchie exacte du XHTML (h1/h2/h3/h4)
- Paragraphes : `<p>` simples, sans attributs
- Listes : `<ul>/<ol><li>` — conserver le type, supprimer attributs
- Tableaux : `<table><thead><tbody><tr><th><td>` — conserver `colspan`/`rowspan` uniquement
- Emphase : `<em>` (italique), `<strong>` (gras)

### Blocs de code

Les livres TeX4ht produisent ce pattern pour les blocs de code :

```html
<!-- Pattern à détecter dans le XHTML nettoyé -->
<figcaption><span>Bloc de code 2.1 :</span><span>Python</span></figcaption>
<div><span>un_scalaire = 4</span></div>
```

```html
<!-- À produire -->
<pre><code class="language-python">un_scalaire = 4</code></pre>
```

Règles :
- Identifier la `<figcaption>` "Bloc de code" → extraire le langage du 2e span
- Le `<div>` suivant contient le code — extraire son texte brut, sans les `<span>`
- Supprimer la figcaption du bloc de code (ce n'est pas une légende de figure)
- Langages autorisés : `python`, `c`, `bash`, `javascript`, `java`, `assembly`
- Si le langage n'est pas reconnu ou absent : `<pre><code>` sans classe

### Figures et images

Avant de restituer une image, analyser l'alt disponible pour décider du rendu.

**L'alt disponible** = 2e span de `<figcaption>` pour les figures, ou attribut `alt` direct pour les imgs orphelines.

---

#### Cas 1 — L'alt est une formule mathématique

Signaux : contient `\` (LaTeX : `\frac`, `\vec`, `\sum`…), ressemble à une expression symbolique (`y = mx + b`, `||v||`, `A^{-1}`), court, sans verbe ni article, pas une phrase en langue naturelle.

```html
<!-- Pattern source -->
<figure>
  <p><img alt="PIC" src="/api/images/slug/formula01.jpg"/></p>
  <figcaption>
    <span>Figure 2.1 :</span>
    <span>\|\mathbf{v}\| = \sqrt{v_1^2 + v_2^2}</span>
  </figcaption>
</figure>
```

```html
<!-- À produire — garder <figure> + <figcaption>, remplacer <img> par math-block -->
<figure>
  <div class="math-block">\|\mathbf{v}\| = \sqrt{v_1^2 + v_2^2}</div>
  <figcaption>Figure 2.1 : ‖v‖ = √(v₁² + v₂²)</figcaption>
</figure>
```

Pour une img orpheline (pas de `<figure>`) avec alt formule :
```html
<!-- À produire -->
<span class="math-inline">\vec{v} = (v_1, v_2, v_3)</span>
```

---

#### Cas 2 — L'alt est du texte / une citation

Signaux : phrase complète qui EST le contenu de l'image (définition, citation, énoncé), pas une description visuelle.

```html
<!-- À produire -->
<blockquote><p>texte de la citation</p></blockquote>
```
ou `<p>texte</p>` si c'est une définition dans le fil du texte.

---

#### Cas 3 — Image réelle ou alt ambigu (défaut)

Signaux : alt vide, `"PIC"`, ou phrase décrivant visuellement le contenu ("Les scalaires sont représentés par des points sur une droite."), diagramme, graphique, illustration.

```html
<!-- Pattern source -->
<figure>
  <p><img alt="PIC" src="/api/images/slug/Image00001.jpg"/></p>
  <figcaption>
    <span>Figure 2.1 :</span>
    <span>Les scalaires sont représentés par des points sur une droite.</span>
  </figcaption>
</figure>
```

```html
<!-- À produire — comportement standard -->
<figure>
  <img src="/api/images/slug/Image00001.jpg" alt="Les scalaires sont représentés par des points sur une droite."/>
  <figcaption>Figure 2.1 : Les scalaires sont représentés par des points sur une droite.</figcaption>
</figure>
```

---

Règles communes :
- Supprimer le `<p>` wrapper autour de `<img>` dans `<figure>`
- `src` est déjà résolu — ne pas modifier
- `<figcaption>` = concaténation des spans en texte plat (ex. "Figure 2.1 : Description.")
- Si `data-missing="true"` sur l'img et pas de formule détectable : `<!-- image manquante : nom.jpg -->`
- **Ne jamais lire les fichiers image**

### Nettoyage résiduel
- Supprimer tous les attributs `class`, `style`, `id` résiduels
- Supprimer les `<span>` sans attributs (unwrap leur contenu)
- Si section résiduelle d'exercices détectée (heading "Practice", "Exercice", "Réponse"…) : la supprimer entièrement
- Tiret cadratin (—) : remplacer par `:` dans les titres, `,` dans le texte

### Ce qu'il ne faut pas faire
- ⛔ Ne pas modifier le texte
- ⛔ Ne pas ajouter de `<section>` ou `<article>` artificiels
- ⛔ Ne pas ajouter de styles inline
- ⛔ Ne pas inventer de contenu absent du XHTML source

---

## Prérequis

- **Backend** sur `http://localhost:8000`
- **`BRAINER_TOKEN`** dans `.env`
- **Livre et chapitre** déjà créés en DB (via `/import-book`)

## Exemple

```
/generate-chapter algebre-lineaire-intuition-math-code 2 books/algebre-lineaire-intuition/OEBPS/text00003.html
```

```
Step 1: ✅ Chapitre 2 — "Vecteurs" (slug: ch02-vecteurs)
        Nettoyage XHTML : 68% tokens économisés
        Images : 18 — URLs embarquées dans le XHTML
        Fichier nettoyé → temp/chapter_algebre-..._ch02_cleaned.xhtml
Step 2: → Lecture du XHTML nettoyé...
        → Restitution HTML5 propre...
        ✅ Écrit dans temp/chapter_algebre-..._ch02_output.html
Step 3: ✅ Mis à jour via API
```

## Resources

### scripts/generate_chapter.py
Nettoie le XHTML, embarque les URLs images, publie le HTML via API.

### scripts/clean_xhtml.py
Supprime exercices, footnotes, balises TeX4ht et attributs inutiles. Appelé automatiquement en Step 1.

### references/base/01_structure.md
Règles HTML5 de sortie avec exemples.
