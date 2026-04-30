# Règles HTML5 de sortie

## Titres
```
h1 / h2 / h3 / h4 — conserver la hiérarchie exacte du XHTML
```

## Paragraphes
```html
<p>Texte</p>
```
Pas d'attributs. Supprimer les `class` XHTML.

## Code

### Texte inline
```html
<code>identifiant</code>
```

### Blocs de code — détection du pattern TeX4ht

Les livres traduits depuis TeX4ht utilisent ce pattern pour les blocs de code :

```html
<!-- Source XHTML -->
<figcaption><span>Bloc de code 2.1 :</span><span>Python</span></figcaption>
<div><span>un_scalaire = 4</span></div>
```

```html
<!-- HTML5 produit -->
<pre><code class="language-python">un_scalaire = 4</code></pre>
```

Règles :
- La `<figcaption>` contenant "Bloc de code" identifie un bloc de code (pas une figure)
- Le 2e `<span>` de la figcaption = langage (normaliser en minuscules)
- Le `<div>` immédiatement suivant contient le code — extraire le texte brut, sans les `<span>`
- Supprimer la `<figcaption>` (ce n'est pas une légende à conserver)
- Langages autorisés : `python`, `c`, `bash`, `javascript`, `java`, `assembly`
- Langage absent ou non reconnu → `<pre><code>` sans classe
- Texte préformaté non-code (terminal, données) → `<pre><code>` sans classe
- Ne jamais modifier le contenu du code

## Listes
```html
<ul><li>...</li></ul>
<ol><li>...</li></ul>
```
Conserver le type. Pas d'attributs.

## Tableaux
```html
<table>
  <thead><tr><th>...</th></tr></thead>
  <tbody><tr><td>...</td></tr></tbody>
</table>
```
Conserver `colspan`/`rowspan` uniquement.

## Figures et images

Analyser l'alt disponible (= 2e span de `<figcaption>`, ou attribut `alt` direct) avant de choisir le rendu.

### Cas 1 — Formule mathématique

Signaux : contient `\` (LaTeX), ressemble à une expression symbolique, court, sans verbe/article.

```html
<!-- Source -->
<figure>
  <p><img alt="PIC" src="formula01.jpg"/></p>
  <figcaption><span>Figure 2.1 :</span><span>\|\mathbf{v}\| = \sqrt{v_1^2 + v_2^2}</span></figcaption>
</figure>
```
```html
<!-- Produit -->
<figure>
  <div class="math-block">\|\mathbf{v}\| = \sqrt{v_1^2 + v_2^2}</div>
  <figcaption>Figure 2.1 : ‖v‖ = √(v₁² + v₂²)</figcaption>
</figure>
```

Img orpheline avec formule :
```html
<span class="math-inline">\vec{v} = (v_1, v_2, v_3)</span>
```

### Cas 2 — Texte / citation

Signaux : phrase complète qui EST le contenu (définition, citation), pas une description visuelle.
```html
<blockquote><p>texte</p></blockquote>
```

### Cas 3 — Image réelle ou alt ambigu (défaut)

Signaux : alt vide, `"PIC"`, ou phrase décrivant visuellement le contenu.

```html
<!-- Source -->
<figure>
  <p><img alt="PIC" src="Image00001.jpg"/></p>
  <figcaption>
    <span>Figure 2.1 :</span>
    <span>Les scalaires sont représentés par des points sur une droite.</span>
  </figcaption>
</figure>
```
```html
<!-- Produit -->
<figure>
  <img src="/api/images/{book-slug}/Image00001.jpg" alt="Les scalaires sont représentés par des points sur une droite."/>
  <figcaption>Figure 2.1 : Les scalaires sont représentés par des points sur une droite.</figcaption>
</figure>
```

Règles communes :
- Supprimer le `<p>` wrapper autour de `<img>` dans `<figure>`
- `src` → `api_url` depuis `images.json` (jamais le src original)
- `alt` → texte du **2e span** de `<figcaption>`, jamais "PIC"
- `<figcaption>` → concaténation des spans en texte plat : `"Figure X.Y : Description."`
- Image manquante (`"exists": false`) sans formule détectable → `<!-- image manquante : foo.png -->`
- Ne jamais lire les fichiers image

## Emphase
```html
<em>terme</em>       <!-- italique -->
<strong>texte</strong>  <!-- gras -->
```

## Ce qu'il ne faut pas ajouter
- ⛔ Pas de `<section>` ou `<article>` artificiels
- ⛔ Pas de styles inline (`style="..."`)
- ⛔ Pas de classes inventées
- ⛔ Pas de contenu absent du XHTML source
