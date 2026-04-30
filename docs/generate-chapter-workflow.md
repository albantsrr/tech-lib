# generate-chapter — workflow

## Arguments

```
/generate-chapter <slug> <num> <xhtml-traduit>
```

- `slug` — identifiant du livre (ex: `algebre-lineaire-intuition-mathematiques-code`)
- `num` — numéro du chapitre dans le livre (ex: `4`)
- `xhtml-traduit` — chemin vers le fichier XHTML traduit par DeepL (ex: `books/MyBook/OEBPS/ch04_fr.xhtml`)

---

## Workflow complet pour un chapitre

### 1. Nettoyer le XHTML source (anglais)

```bash
source venv/bin/activate
python scripts/clean_xhtml.py books/<BookDir>/OEBPS/ch04.xhtml
# → books/<BookDir>/OEBPS/ch04_clean.xhtml
```

Supprime : balises de balisage EPUB (class, style, id, namespaces), spans TeX4ht, ancres de page, **blocs exercices**.  
Rapport affiché : savings en tokens et nombre d'exercices supprimés.

### 2. Traduire avec DeepL

Envoyer `ch04_clean.xhtml` à DeepL (interface web ou API).  
Sauvegarder la traduction sous `ch04_fr.xhtml` dans le même répertoire ou dans `temp/`.

### 3. Restituer le HTML avec Claude

```
/generate-chapter algebre-lineaire-intuition-mathematiques-code 4 books/<BookDir>/OEBPS/ch04_fr.xhtml
```

Claude :
1. Lance `generate_chapter.py` pour vérifier le chapitre et extraire `images.json`
2. Lit le XHTML traduit + `images.json`
3. Produit un HTML5 propre (structure + images + nettoyage résiduel)
4. Écrit dans `temp/chapter_{slug}_ch04_output.html`
5. Publie via API (`--push`)

---

## Pourquoi ce workflow (vs l'ancien)

| Aspect | Ancien (Claude traduit) | Nouveau (DeepL + Claude restitue) |
|--------|------------------------|-----------------------------------|
| Tokens Claude | ~30-50K par chapitre | ~5-15K par chapitre |
| Chunking | Obligatoire (3000 mots/chunk) | Inutile |
| Sous-agents | Oui (1 par chunk) | Non |
| Sessions | Multiples | 1 seule |
| Coût | Élevé | Faible |
