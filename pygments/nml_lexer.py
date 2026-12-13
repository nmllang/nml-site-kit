from pygments.lexer import RegexLexer, words
from pygments.token import Keyword, Name, Number, String, Comment, Operator, Text


class NmlLexer(RegexLexer):
    name = "nml"
    aliases = ["nml"]
    filenames = ["*.nml"]
    tokens = {
        "root": [
            (r"!.*$", Comment.Single),
            (r'"[^"\n]*"', String),
            (words(("model", "variable", "equation", "algorithm", "end", "if", "then", "else"), suffix=r"\b"), Keyword),
            (r"\b\d+(\.\d+)?([eE][+-]?\d+)?\b", Number),
            (r"[=+\-*/<>]", Operator),
            (r"[A-Za-z_]\w*", Name),
            (r"\s+", Text),
            (r".", Text),
        ],
    }
