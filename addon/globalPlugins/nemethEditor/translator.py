"""Small, strict Nemeth parser. No NVDA or third-party dependencies.

Only the explicitly documented subset is supported. This is not a general
Nemeth back-translator; unknown cells and malformed expressions raise errors.
"""


class TranslationError(ValueError):
    pass


def cell(dots):
    return chr(0x2800 + sum(1 << (int(d) - 1) for d in str(dots)))


DIGITS = {cell(d): str(n) for n, d in enumerate(
    (356, 2, 23, 25, 256, 26, 235, 2356, 236, 35))}
LETTERS = {cell(d): chr(97 + n) for n, d in enumerate((
    1, 12, 14, 145, 15, 124, 1245, 125, 24, 245, 13, 123,
    134, 1345, 135, 1234, 12345, 1235, 234, 2345, 136,
    1236, 2456, 1346, 13456, 1356))}
SIGNS = {
    cell(346): '+', cell(36): '-', cell(12356): '(',
    cell(23456): ')', cell(1456): 'FRAC', cell(34): 'OVER',
    cell(3456): 'END', cell(46): '.',
}
BRF = " A1B'K2L@CIF/MSP\"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\\0Z7(_?W]#Y)="


def normalize(text, brf=False):
    if brf:
        result = []
        for c in text:
            if c in '\r\n\t':
                result.append(' ')
            elif c.upper() in BRF:
                result.append(chr(0x2800 + BRF.index(c.upper())))
            else:
                raise TranslationError('Invalid BRF character: ' + repr(c))
        text = ''.join(result)
    for i, c in enumerate(text):
        if not (0x2800 <= ord(c) <= 0x283f or c.isspace()):
            raise TranslationError('Expected six-dot Unicode braille at position %d.' % (i + 1))
    return text.replace(chr(0x2800), ' ')


def _tokens(text):
    out = []
    i = 0
    while i < len(text):
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if text.startswith(cell(46) + cell(13), i):
            out.append(('=', '='))
            i += 2
            continue
        if text.startswith(cell(4) + cell(16), i):
            out.append(('*', r'\times'))
            i += 2
            continue
        # A numeric indicator is accepted only immediately before a number.
        if c == cell(3456) and i + 1 < len(text) and text[i + 1] in DIGITS:
            i += 1
            c = text[i]
        if c in DIGITS:
            number = ''
            while i < len(text) and text[i] in DIGITS:
                number += DIGITS[text[i]]
                i += 1
            if i < len(text) and text[i] == cell(46) and not text.startswith(cell(46) + cell(13), i):
                number += '.'
                i += 1
                start = i
                while i < len(text) and text[i] in DIGITS:
                    number += DIGITS[text[i]]
                    i += 1
                if start == i:
                    raise TranslationError('A decimal point must be followed by digits.')
            out.append(('ATOM', number))
            continue
        if c in LETTERS:
            out.append(('ATOM', LETTERS[c]))
        elif c in SIGNS:
            out.append((SIGNS[c], SIGNS[c]))
        else:
            raise TranslationError('Unsupported Nemeth cell at position %d: U+%04X.' % (i + 1, ord(c)))
        i += 1
    return out


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos][0] if self.pos < len(self.tokens) else None

    def take(self, kind):
        if self.peek() != kind:
            raise TranslationError('Expected %s at token %d.' % (kind, self.pos + 1))
        value = self.tokens[self.pos][1]
        self.pos += 1
        return value

    def atom(self):
        kind = self.peek()
        if kind in ('+', '-'):
            return self.take(kind) + self.atom()
        if kind == 'ATOM':
            return self.take(kind)
        if kind == '(':
            self.take('(')
            value = self.expression()
            self.take(')')
            return '(' + value + ')'
        if kind == 'FRAC':
            self.take('FRAC')
            numerator = self.expression()
            self.take('OVER')
            denominator = self.expression()
            self.take('END')
            return r'\frac{' + numerator + '}{' + denominator + '}'
        raise TranslationError('Expected a number, letter, parenthesis or fraction at token %d.' % (self.pos + 1))

    def product(self):
        value = self.atom()
        while self.peek() == '*':
            op = self.take('*')
            value += ' ' + op + ' ' + self.atom()
        return value

    def expression(self):
        value = self.product()
        while self.peek() in ('+', '-'):
            op = self.take(self.peek())
            value += ' ' + op + ' ' + self.product()
        return value


def translate(text, brf=False):
    """Return LaTeX without math delimiters, or raise TranslationError."""
    if len(text) > 4096:
        raise TranslationError('Please convert at most 4096 characters at a time.')
    tokens = _tokens(normalize(text, brf))
    if not tokens:
        raise TranslationError('Enter a Nemeth expression first.')
    parser = _Parser(tokens)
    try:
        value = parser.expression()
        if parser.peek() == '=':
            parser.take('=')
            value += ' = ' + parser.expression()
        if parser.peek() is not None:
            raise TranslationError('Unexpected or unsupported notation at token %d.' % (parser.pos + 1))
        return value
    except RecursionError:
        raise TranslationError('Expression nesting is too deep.') from None
