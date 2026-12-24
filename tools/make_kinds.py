"""Writes kinds.blood: which file endings hold code, documents or settings, taken from semble (MIT).

    python tools/make_kinds.py      needs semble installed
"""
import textwrap
from semble.index.files import get_extensions
from semble.types import ContentType as T
extra = {T.CODE: [".blood"], T.DOCS: [], T.CONFIG: []}
out = ["/// Made by tools/make_kinds.py from the list in semble, which is under the MIT licence. Each ending has a space on both sides.", "namespace scent"]
for t in T:
    words = sorted({*get_extensions([t]), *extra[t]})
    text = "\n".join(f" {x} " for x in textwrap.wrap(" ".join(words), 116))
    out.append(f'pub const {t.name}: str = "{text}";')
open("kinds.blood", "w").write("\n".join(out) + "\n")
