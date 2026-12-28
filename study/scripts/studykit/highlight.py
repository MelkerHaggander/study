"""Colours and line numbers for code blocks, written as spans that ``assets/styles.css`` styles.

``code_html(source, language)`` returns the escaped source of a known programming language with

* ``<span class="tok-k">`` around keywords, ``tok-b`` around common built-in names, ``tok-s`` around strings and
  ``tok-c`` around comments,
* one ``<span class="line">`` per line when the code has two or more lines. The stylesheet writes the line numbers
  before these spans. The line breaks stay outside them, so copied code is exactly the source.

Other blocks (program output, plain text, an unknown language) come back escaped and otherwise unchanged. The
colours are a reading aid, not a parser: a token that a pattern misses only keeps the normal text colour.
"""
from __future__ import annotations

import html
import re

_C_COMMENT = r"//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)"
_HASH_COMMENT = r"(?<![^\s;(){}])#[^\n]*"
_STRING = r'"(?:\\.|[^"\\\n])*"?|\'(?:\\.|[^\'\\\n])*\'?'
_TEMPLATE = r"`(?:\\[\s\S]|[^`\\])*`?"
_TRIPLE = r'"""[\s\S]*?(?:"""|\Z)|\'\'\'[\s\S]*?(?:\'\'\'|\Z)'

# language: (comments, strings, keywords, built-in names)
_LANGUAGES = {
    "python": (r"#[^\n]*", r"(?:\b[rRbBuUfF]{1,2})?(?:" + _TRIPLE + "|" + _STRING + ")",
               "False None True and as assert async await break class continue def del elif else except finally for from "
               "global if import in is lambda nonlocal not or pass raise return try while with yield",
               "abs all any bool dict enumerate filter float format input int isinstance len list map max min next object "
               "open print range repr reversed round set sorted str sum super tuple type zip"),
    "javascript": (_C_COMMENT, _TEMPLATE + "|" + _STRING,
                   "async await break case catch class const continue debugger default delete do else enum export extends "
                   "false finally for from function get if implements import in instanceof interface let new null of "
                   "private protected public readonly return set static super switch this throw true try type typeof "
                   "undefined var void while yield",
                   "Array Boolean Date JSON Map Math Number Object Promise Set String console document fetch window"),
    "java": (_C_COMMENT, _TRIPLE + "|" + _STRING,
             "abstract boolean break byte case catch char class continue default do double else enum extends false final "
             "finally float for if implements import instanceof int interface long new null package private protected "
             "public record return short static super switch this throw throws true try var void while",
             "ArrayList Boolean Double HashMap Integer List Map Math Object Scanner String System"),
    "kotlin": (_C_COMMENT, _TRIPLE + "|" + _STRING,
               "as break by class companion continue data do else enum false for fun if import in interface internal is "
               "null object open override package private protected public return sealed super this throw true try val "
               "var when while",
               "Array Boolean Double Int List Long Map String listOf mapOf mutableListOf print println readln"),
    "c": (_C_COMMENT + r"|^[ \t]*#[^\n]*", _STRING,
          "auto bool break case char const continue default do double else enum extern false float for goto if inline int "
          "long nullptr register return short signed sizeof static struct switch true typedef union unsigned void "
          "volatile while",
          "NULL calloc fgets free main malloc printf puts scanf size_t strcmp strcpy strlen"),
    "cpp": (_C_COMMENT + r"|^[ \t]*#[^\n]*", _STRING,
            "auto bool break case catch char class const constexpr continue default delete do double else enum explicit "
            "false float for friend if inline int long namespace new nullptr operator override private protected public "
            "return short signed sizeof static struct switch template this throw true try typename union unsigned using "
            "virtual void while",
            "cin cout endl main make_unique map printf set size_t std string unique_ptr vector"),
    "csharp": (_C_COMMENT, r'[$@]{0,2}"(?:\\.|[^"\\\n])*"?|' + _STRING,
               "abstract as async await base bool break byte case catch char class const continue decimal default do "
               "double else enum false finally float for foreach get if in int interface internal is long namespace new "
               "null object out override private protected public readonly record ref return sealed set static string "
               "struct switch this throw true try using var virtual void while",
               "Console Convert DateTime Dictionary Exception Int32 List Math String Task"),
    "go": (_C_COMMENT, _TEMPLATE + "|" + _STRING,
           "break case chan const continue default defer else fallthrough false for func go goto if import interface map "
           "nil package range return select struct switch true type var",
           "append bool byte cap error float64 fmt int int64 len make new panic print println rune string"),
    "rust": (_C_COMMENT, r'"(?:\\[\s\S]|[^"\\])*"?',
             "as async await break const continue crate else enum extern false fn for if impl in let loop match mod move "
             "mut pub ref return self static struct super trait true type unsafe use where while",
             "Box Err None Ok Option Result Some String Vec bool char f64 format i32 i64 println str u32 u64 usize vec"),
    "swift": (_C_COMMENT, _TRIPLE + "|" + _STRING,
              "as break case catch class continue default defer do else enum extension false for func guard if import in "
              "init let nil override private protocol public return self static struct super switch throw throws true "
              "try var where while",
              "Array Bool Dictionary Double Int Set String print readLine"),
    "php": (_C_COMMENT + "|" + _HASH_COMMENT, _STRING,
            "abstract and as break case catch class const continue default do echo else elseif extends false final for "
            "foreach function global if implements include instanceof interface namespace new null or private protected "
            "public require return static switch this throw true try use while",
            "array count explode implode isset print printf str_replace strlen var_dump"),
    "ruby": (_HASH_COMMENT, _STRING,
             "BEGIN END alias and begin break case class def do else elsif end ensure false for if in module next nil not "
             "or redo rescue retry return self super then true undef unless until when while yield",
             "attr_accessor attr_reader gets p print puts raise require"),
    "r": (r"#[^\n]*", _STRING,
          "FALSE Inf NA NULL NaN TRUE break else for function if in next repeat return while",
          "apply c cat data.frame factor head ggplot lapply length library list lm matrix mean median paste plot print "
          "read.csv sapply sd seq str sum summary table"),
    "sql": (r"--[^\n]*|/\*[\s\S]*?(?:\*/|\Z)", r"'(?:''|[^'\n])*'?",
            "add all alter and as asc begin between by case check column commit constraint create cross default delete "
            "desc distinct drop else end exists false foreign from full group having in index inner insert into is join "
            "key left like limit not null offset on or order outer primary references right rollback select set table "
            "then true union unique update values view when where with",
            "avg boolean char coalesce count date decimal float int integer max min numeric now round sum text timestamp "
            "varchar"),
    "bash": (_HASH_COMMENT, _STRING,
             "case do done elif else esac exit export fi for function if in local return set then until while",
             "awk cat cd chmod cp curl echo find git grep head ls mkdir mv npm pip python python3 pwd rm sed sort sudo "
             "tail touch"),
    "powershell": (_HASH_COMMENT, _STRING,
                   "begin break catch continue do else elseif end exit filter finally for foreach function if in param "
                   "process return switch throw trap try until while",
                   "Copy-Item ForEach-Object Get-ChildItem Get-Content New-Item Remove-Item Select-Object Set-Location "
                   "Where-Object Write-Host Write-Output"),
}
_ALIASES = {"py": "python", "python3": "python", "js": "javascript", "jsx": "javascript", "mjs": "javascript",
            "node": "javascript", "ts": "javascript", "tsx": "javascript", "typescript": "javascript", "kt": "kotlin",
            "h": "c", "c++": "cpp", "cc": "cpp", "hpp": "cpp", "cs": "csharp", "golang": "go", "rs": "rust", "rb": "ruby",
            "sh": "bash", "shell": "bash", "zsh": "bash", "ps1": "powershell", "htm": "html", "xml": "html",
            "svg": "html", "sqlite": "sql", "mysql": "sql", "postgresql": "sql", "scss": "css"}
_NO_CASE = frozenset({"sql", "powershell"})
_SHELLS = frozenset({"bash", "powershell"})  # no line numbers: commands are typed one at a time

_TAG = re.compile(r"(?P<c><!--[\s\S]*?(?:-->|\Z))|(?P<tag></?[A-Za-z][^<>]*>?)")
_IN_TAG = re.compile(r"(?P<k>^</?[\w:-]+|/?>$)|(?P<s>\"[^\"]*\"?|'[^']*'?)|(?P<b>[\w:@.-]+(?==))")
_JSON = re.compile(r'(?P<b>"(?:\\.|[^"\\\n])*"(?=\s*:))|(?P<s>"(?:\\.|[^"\\\n])*"?)|(?P<k>\b(?:true|false|null)\b)')
_CSS = re.compile(r"(?P<c>/\*[\s\S]*?(?:\*/|\Z))|(?P<s>" + _STRING + r")|(?P<k>@[\w-]+)|(?P<b>(?<![\w-])[\w-]+(?=:\s))")
# These three need patterns of their own.
_patterns: dict[str, re.Pattern] = {"html": _TAG, "json": _JSON, "css": _CSS}


def _esc(text: str) -> str:
    return html.escape(text, quote=False).replace('"', "&quot;")


def _pattern(language: str) -> re.Pattern:
    if language not in _patterns:
        comments, strings, keywords, names = _LANGUAGES[language]
        parts = [f"(?P<c>{comments})", f"(?P<s>{strings})"]
        end = r"(?![\w-])" if language in _SHELLS else r"(?!\w)"  # a shell name can hold a hyphen
        for group, words in (("k", keywords), ("b", names)):
            # The longest name first. "print" counts, "other.print" does not.
            listed = "|".join(re.escape(w) for w in sorted(words.split(), key=len, reverse=True))
            parts.append(rf"(?P<{group}>(?<![\w.$@])(?:{listed}){end})")
        flags = re.MULTILINE | (re.IGNORECASE if language in _NO_CASE else 0)
        _patterns[language] = re.compile("|".join(parts), flags)
    return _patterns[language]


def _scan(pattern: re.Pattern, source: str):
    """Yield (class or None, text) pairs that together are exactly ``source``."""
    at = 0
    for m in pattern.finditer(source):
        if m.start() > at:
            yield None, source[at:m.start()]
        if m.lastgroup == "tag":
            yield from _scan(_IN_TAG, m.group())
        elif m.group():
            yield m.lastgroup, m.group()
        at = m.end()
    if at < len(source):
        yield None, source[at:]


def code_html(source: str, language: str) -> str:
    """The HTML inside ``<code>`` for one block. ``language`` is the lower-case word after the fence, or ''."""
    language = _ALIASES.get(language, language)
    if language not in _LANGUAGES and language not in _patterns:
        return _esc(source)
    lines = [""]
    for cls, text in _scan(_pattern(language), source):
        for i, part in enumerate(text.split("\n")):
            if i:
                lines.append("")
            if part:
                lines[-1] += f'<span class="tok-{cls}">{_esc(part)}</span>' if cls else _esc(part)
    tail = "\n" if len(lines) > 1 and not lines[-1] else ""
    if tail:
        lines.pop()
    if len(lines) > 1 and language not in _SHELLS:
        lines = [f'<span class="line">{line}</span>' for line in lines]
    return "\n".join(lines) + tail
