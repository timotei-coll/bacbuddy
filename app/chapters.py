"""The chapter of the syllabus (programa BAC) that each exercise belongs to, for the progress panel.

Decided from the item number (each place of the BAC paper has a fixed topic) and, where one place
can hold several topics, from words of the statement. Free and instant: no AI."""
import re

NAMES = {
    # Mathematics M_mate-info
    "m_numere": ("Numere reale, puteri, logaritmi", "Real numbers, powers, logarithms"),
    "m_complexe": ("Numere complexe", "Complex numbers"),
    "m_progresii": ("Progresii", "Progressions"),
    "m_functii": ("Funcții", "Functions"),
    "m_ecuatii": ("Ecuații (exponențiale, logaritmice, iraționale)", "Equations (exponential, log, radical)"),
    "m_combinatorica": ("Combinatorică și probabilități", "Combinatorics and probability"),
    "m_vectori": ("Vectori și geometrie analitică", "Vectors and analytic geometry"),
    "m_trigonometrie": ("Trigonometrie și geometrie", "Trigonometry and geometry"),
    "m_matrice": ("Matrice, determinanți, sisteme", "Matrices, determinants, systems"),
    "m_legi": ("Legi de compoziție", "Binary operations"),
    "m_polinoame": ("Polinoame", "Polynomials"),
    "m_derivate": ("Derivate și limite", "Derivatives and limits"),
    "m_integrale": ("Integrale", "Integrals"),
    # Computer Science C/C++
    "i_expresii": ("Expresii C/C++", "C/C++ expressions"),
    "i_algoritmi": ("Algoritmi în pseudocod", "Pseudocode algorithms"),
    "i_subprograme": ("Subprograme și recursivitate", "Functions and recursion"),
    "i_backtracking": ("Backtracking și combinatorică", "Backtracking and combinatorics"),
    "i_grafuri": ("Grafuri", "Graphs"),
    "i_arbori": ("Arbori", "Trees"),
    "i_structuri": ("Structuri (struct)", "Structures (struct)"),
    "i_matrice": ("Tablouri bidimensionale", "2D arrays"),
    "i_siruri": ("Șiruri de caractere", "Strings"),
    "i_eficienta": ("Fișiere și algoritmi eficienți", "Files and efficient algorithms"),
}

_STRUCT = re.compile(r"memoreaz[ăa][^.]{0,40}(simultan|pentru|datele|primul|date despre)|câmpuri|struct", re.I)
_MATRIX = re.compile(r"tablou bidimensional|matrice|rânduri", re.I)
_STRING = re.compile(r"caracter|cuvânt|cuvinte|text|note", re.I)


def of(subject: str, item: str, text: str) -> str:
    """The chapter key of one exercise (see NAMES)."""
    t = text or ""
    if subject == "matematica":
        top = item.split(".")[0]
        if item == "I.1":
            if re.search(r"complex|i\^2", t):
                return "m_complexe"
            return "m_progresii" if "progresi" in t else "m_numere"
        if top == "I":
            return {"I.2": "m_functii", "I.3": "m_ecuatii", "I.4": "m_combinatorica",
                    "I.5": "m_vectori", "I.6": "m_trigonometrie"}.get(item, "m_numere")
        if item.startswith("II.1"):
            return "m_matrice"
        if item.startswith("II.2"):
            return "m_polinoame" if "polinom" in t else "m_legi"
        return "m_derivate" if item.startswith("III.1") else "m_integrale"
    # informatica
    if item.startswith("II.1"):
        return "i_algoritmi"
    if item == "I.1":
        return "i_expresii"
    if item == "III.3":
        return "i_eficienta"
    if item == "III.1":
        return "i_subprograme"
    if "backtracking" in t:
        return "i_backtracking"
    if "arbore" in t:
        return "i_arbori"
    if re.search(r"\bgraf", t):
        return "i_grafuri"
    if _MATRIX.search(t):
        return "i_matrice"
    if _STRUCT.search(t):
        return "i_structuri"
    if "subprogram" in t.lower():
        return "i_subprograme"
    if _STRING.search(t):
        return "i_siruri"
    return "i_backtracking" if item == "I.3" else "i_algoritmi"


def name(key: str, lang: str) -> str:
    ro, en = NAMES.get(key, (key, key))
    return en if lang == "en" else ro
