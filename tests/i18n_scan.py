"""Détection de textes en dur (français ou anglais) hors des dictionnaires i18n : cartes JS et modules Python.

Module utilitaire des tests (aucune dépendance). Une chaîne est suspecte si elle contient un caractère accentué
français ou un mot courant du français / de l'anglais d'interface, et n'est ni dans un dictionnaire, ni sur la liste blanche.
"""

from __future__ import annotations

import re

FR_ACCENT = re.compile(r"[àâçéèêëîïôûùüÿœÀÂÇÉÈÊËÎÏÔÛÙÜŒ]")
FR_WORDS = re.compile(
    r"\b(le|la|les|des|une|aucun|aucune|chargement|ouvrir|fermer|supprimer|ajouter|enregistrer|annuler|"
    r"erreur|séjour|serrure|porte|batterie|connexion|arrivée|départ|jour|jours|heure|mois|semaine)\b", re.I)
EN_WORDS = re.compile(
    r"\b(loading|open|close|delete|remove|add|save|cancel|error|stay|lock|door|battery|connection|arrival|"
    r"departure|today|yesterday|none|no data|failed|success|enable|disable|enabled|disabled)\b", re.I)

# Noms de produits, termes techniques ou valeurs d'API acceptés tels quels.
ALLOW = {
    "Nuki", "Nuki Accès XA", "Smart Lock", "Keypad", "Opener", "Ring to Open", "Leaflet", "Google Maps", "Waze",
    "Apple Plans", "Apple Maps", "OpenStreetMap", "Français", "English",
}

def _strip_block(text: str, start_pattern: str) -> str:
    """Retire le bloc ``{ ... }`` qui suit ``start_pattern`` (équilibrage des accolades, chaînes ignorées)."""
    m = re.search(start_pattern, text)
    if not m:
        return text
    i = text.index("{", m.end() - 1)
    depth, j, quote = 0, i, ""
    while j < len(text):
        c = text[j]
        if quote:
            if c == "\\":
                j += 1
            elif c == quote:
                quote = ""
        elif c in "\"'`":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    return text[:i] + "{}" + text[j + 1:]


_ATTR_TEXT = re.compile(r"""\b(?:title|placeholder|aria-label|alt)=(["'])(.*?)\1""", re.S)


def _tokens(src: str) -> list[str]:
    """Littéraux texte d'un source JS : chaînes, parties fixes des gabarits (récursif), sans commentaires ni regex."""
    out: list[str] = []
    n = len(src)

    def template(i: int) -> int:
        """``i`` est après la quote ouvrante ; renvoie l'indice après la quote fermante."""
        buf: list[str] = []
        while i < n:
            c = src[i]
            if c == "\\":
                i += 2
                continue
            if c == "`":
                out.append("".join(buf))
                return i + 1
            if c == "$" and src[i + 1:i + 2] == "{":
                buf.append(" ")
                i = code(i + 2, stop_at_brace=True)
                continue
            buf.append(c)
            i += 1
        return i

    def code(i: int, stop_at_brace: bool = False) -> int:
        depth, prev = 0, ""
        while i < n:
            c = src[i]
            if c == "/" and src[i + 1:i + 2] == "/":
                i = src.find("\n", i)
                i = n if i < 0 else i
                continue
            if c == "/" and src[i + 1:i + 2] == "*":
                i = src.find("*/", i) + 2
                continue
            if c in "\"'":
                j = i + 1
                while j < n and src[j] != c:
                    j += 2 if src[j] == "\\" else 1
                out.append(src[i + 1:j])
                i, prev = j + 1, "s"
                continue
            if c == "`":
                i, prev = template(i + 1), "s"
                continue
            if c == "/" and prev in ("", "(", ",", "=", ":", "[", "!", "&", "|", "?", "{", "}", ";", "r"):
                j, in_class = i + 1, False
                while j < n and (in_class or src[j] != "/"):
                    if src[j] == "\\":
                        j += 1
                    elif src[j] == "[":
                        in_class = True
                    elif src[j] == "]":
                        in_class = False
                    j += 1
                i, prev = j + 1, "s"
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                if stop_at_brace and depth == 0:
                    return i + 1
                depth -= 1
            if not c.isspace():
                prev = c if not c.isalnum() and c not in "_$" else "w"
                if c.isalnum() and src[i:i + 6] == "return":
                    prev = "r"
            i += 1
        return i

    code(0)
    return out


def js_suspects(source: str) -> list[str]:
    """Textes visibles dans le JS (hors dictionnaires et commentaires) qui ressemblent à du texte d'interface."""
    for pattern in (r"const \w+_I18N\s*=\s*\{", r"const NAM_ED\s*=\s*\{", r"const I18N\s*=\s*\{"):
        source = _strip_block(source, pattern)
    found: list[str] = []
    for lit in _tokens(source):
        texts = [m.group(2) for m in _ATTR_TEXT.finditer(lit)]
        texts.append(re.sub(r"<[^>]*>", " ", lit))
        for text in texts:
            text = text.strip()
            if len(text) < 3 or text in ALLOW or text.startswith(("mdi:", "--", ".", "#", "[")):
                continue
            if re.fullmatch(r"[a-z0-9_\-:.]+", text) or "{" in text or ";" in text:
                continue  # identifiant, valeur d'API ou CSS
            if " / " in text or text == "Français":
                continue  # libellé bilingue volontaire (customCards) ou nom de langue
            if FR_ACCENT.search(text) or FR_WORDS.search(text) or EN_WORDS.search(text):
                found.append(text)
    return found


def py_suspects(source: str) -> list[str]:
    """Chaînes Python (hors docstrings) en français : les textes visibles passent par ``messages.py`` ou les traductions."""
    import ast

    tree = ast.parse(source)
    doc_ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
                doc_ids.add(id(body[0].value))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_ids:
            text = node.value.strip()
            if len(text) >= 3 and text not in ALLOW and (FR_ACCENT.search(text) or FR_WORDS.search(text)):
                found.append(text)
    return found
