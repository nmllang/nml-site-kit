from pygments.lexer import RegexLexer
from pygments.token import Keyword, Name, String, Comment, Text


class EbnfLexer(RegexLexer):
    name = "ebnf"
    aliases = ["ebnf"]
    filenames = ["*.ebnf"]
    tokens = {
        "root": [
            (r"\(\*[\s\S]*?\*\)", Comment.Multiline),
            (r'"[^"\n]*"', String),
            (r"::=|\||\[|\]|\{|\}", Keyword),
            (r"[A-Za-z_][\w-]*", Name),
            (r"\s+", Text),
            (r".", Text),
        ],
    }
