---
name: import-book
description: Import a book from an EPUB into the database by mirroring its structure faithfully.
---

# Import Book

## Overview

Ce skill importe la structure d'un livre EPUB dans la base Brainer en miroir fidèle : les parties et chapitres reflètent exactement l'organisation du livre original.

**Prérequis :** Le livre doit avoir été traité par `/reformat-epub` pour générer `course-plan.json`.

## Workflow

### Step 0 : Trouver le plan du livre

Lancer le script pour vérifier l'état :

```bash
source brainer_venv/bin/activate
python .claude/skills/import-book/scripts/import_book.py "Book Directory Name"
```

Le script cherche `books/<book-dir>/course-plan.json` — généré par `/reformat-epub`.

### Step 1 : Charger la structure originale

Lire `books/<book-dir>/course-plan.json` :
- Métadonnées du livre (titre, auteur)
- Structure des parties et chapitres telle que dans le livre
- Fichiers source XHTML correspondants

### Step 2 : Créer la structure en base

```bash
python .claude/skills/import-book/scripts/import_book.py "Book Directory Name"
```

Le script crée automatiquement :
1. Le livre (`POST /api/books`)
2. Les parties (`POST /api/books/{slug}/parts`)
3. Les chapitres (`POST /api/books/{slug}/chapters`) — avec placeholder de contenu
4. `books/<book-dir>/source-map.json` — mapping chapitres → fichiers XHTML (utilisé par `/generate-chapter`)

### Step 3 : Rapport

Afficher :
- ✅ Livre créé avec slug
- Nombre de parties et chapitres
- Lien vers `http://localhost:3000/books/{slug}`
- Source map sauvegardé dans `books/<book-dir>/source-map.json`

## Notes importantes

- **Backend requis** sur `http://localhost:8000`
- **`BRAINER_TOKEN` requis** pour les endpoints protégés :
  ```bash
  curl -s -X POST http://localhost:8000/api/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"you@example.com","password":"yourpassword"}' \
    | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])"
  export BRAINER_TOKEN=<token>
  ```
- Le contenu des chapitres est ajouté séparément via `/generate-chapter`
- Si le slug existe déjà en base, l'API retourne une erreur

## Exemple

```
/import-book "Computer Systems A Programmers Perspective"
```

1. ✅ Plan chargé : Computer Systems: A Programmer's Perspective — 5 parties, 12 chapitres
2. ✅ Livre créé : "Computer Systems: A Programmer's Perspective"
3. ✅ 5 parties créées
4. ✅ 12 chapitres créés (placeholder de contenu)
5. 📌 Source map sauvegardé

## Script reference

`.claude/skills/import-book/scripts/import_book.py` :
- Cherche `books/*/course-plan.json`
- Crée livre/parties/chapitres via API `/api/books/` directement depuis `course-plan.json`
- Écrit `books/{book-dir}/source-map.json`
