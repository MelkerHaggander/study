"""highlight.py: colours and line numbers in code blocks, without changing the code."""
from __future__ import annotations

import html
import re

import pytest

from studykit.highlight import _ALIASES, _LANGUAGES, code_html

TAG = re.compile(r"<[^>]*>")
HOSTILE = '''x = "</code></pre><script>alert(1)</script>" # & <b> 'it\\'s'
/* open <i>
"""also open
`tick ${x} &amp; <!-- a <a href='u">text
if (a<b && c>d) { }
'''


def plain(markup: str) -> str:
    return html.unescape(TAG.sub("", markup))


@pytest.mark.parametrize("language", [*_LANGUAGES, *_ALIASES, "html", "json", "css", "text", "", "nonsense"])
def test_the_code_itself_never_changes(language):
    for source in (HOSTILE, HOSTILE.rstrip("\n"), "", "\n", "one line", "a\n\nb\n"):
        out = code_html(source, language)
        assert plain(out) == source
        assert set(TAG.findall(out)) <= {'<span class="line">', "</span>", *(f'<span class="tok-{c}">' for c in "kbsc")}
        assert out.count("<span") == out.count("</span>")


def test_python_words_strings_and_comments():
    out = code_html('def reminder():\n    print("if in print")  # for you\nobj.print(reprint)', "python")
    assert out == ('<span class="line"><span class="tok-k">def</span> reminder():</span>\n'
                   '<span class="line">    <span class="tok-b">print</span>(<span class="tok-s">&quot;if in print&quot;</span>)  '
                   '<span class="tok-c"># for you</span></span>\n'
                   '<span class="line">obj.print(reprint)</span>')


def test_a_string_over_several_lines_stays_inside_each_line():
    out = code_html('"""one\ntwo"""\n', "python")
    assert out == ('<span class="line"><span class="tok-s">&quot;&quot;&quot;one</span></span>\n'
                   '<span class="line"><span class="tok-s">two&quot;&quot;&quot;</span></span>\n')


@pytest.mark.parametrize("source,language", [("x = 1\n", "python"), ("ls\ncd ..\n", "bash"), ("dir\ncls\n", "powershell"),
                                             ("1\n2\n", ""), ("1\n2\n", "text")])
def test_no_line_numbers_for_single_lines_commands_and_output(source, language):
    assert 'class="line"' not in code_html(source, language)


def test_unknown_languages_are_only_escaped():
    assert code_html('if a < "b" & c:\n  1\n', "nonsense") == "if a &lt; &quot;b&quot; &amp; c:\n  1\n"
