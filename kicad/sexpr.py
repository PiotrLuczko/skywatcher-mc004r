"""Minimalny parser/serializer S-wyrażeń KiCada (listy, atomy, napisy w cudzysłowach)."""


class Str(str):
    """Atom, który był napisem w cudzysłowie (zachowujemy rozróżnienie przy zapisie)."""


def parse(text):
    tokens, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in ' \t\r\n':
            i += 1
        elif c in '()':
            tokens.append(c); i += 1
        elif c == '"':
            j, buf = i + 1, []
            while text[j] != '"':
                if text[j] == '\\':
                    buf.append(text[j:j + 2]); j += 2
                else:
                    buf.append(text[j]); j += 1
            tokens.append(Str(''.join(buf))); i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()':
                j += 1
            tokens.append(text[i:j]); i = j
    stack = [[]]
    for t in tokens:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0]


def dump(x, ind=0):
    if isinstance(x, list):
        if not any(isinstance(e, list) for e in x):
            return '(' + ' '.join(dump(e) for e in x) + ')'
        head = [dump(e) for e in x if not isinstance(e, list)]
        out = '(' + ' '.join(head)
        for e in x:
            if isinstance(e, list):
                out += '\n' + '\t' * (ind + 1) + dump(e, ind + 1)
        return out + '\n' + '\t' * ind + ')'
    if isinstance(x, Str):
        return '"' + x.replace('"', '\\"') + '"' if '\\' not in x else '"' + x + '"'
    return str(x)


def find(lst, key):
    return [e for e in lst if isinstance(e, list) and e and e[0] == key]


def first(lst, key):
    r = find(lst, key)
    return r[0] if r else None
