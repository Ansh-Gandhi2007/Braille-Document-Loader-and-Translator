import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('translator', ROOT / 'addon/globalPlugins/nemethEditor/translator.py')
translator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(translator)
t = translator.translate
c = translator.cell


class TranslatorTests(unittest.TestCase):
    def test_arithmetic_and_equality(self):
        self.assertEqual(t(c(3456) + c(23) + c(346) + c(25) + ' ' + c(46) + c(13) + ' ' + c(26)), '2 + 3 = 5')

    def test_all_digits(self):
        self.assertEqual(t(''.join(c(d) for d in (356, 2, 23, 25, 256, 26, 235, 2356, 236, 35))), '0123456789')

    def test_decimal_and_times(self):
        self.assertEqual(t(c(2) + c(46) + c(26) + c(4) + c(16) + c(23)), r'1.5 \times 2')

    def test_fraction(self):
        self.assertEqual(t(c(1456) + c(2) + c(34) + c(23) + c(3456)), r'\frac{1}{2}')

    def test_parentheses_and_variable(self):
        self.assertEqual(t(c(12356) + c(1346) + c(36) + c(2) + c(23456)), '(x - 1)')

    def test_brf(self):
        self.assertEqual(len(translator.BRF), 64)
        self.assertEqual(len(set(translator.BRF)), 64)
        self.assertEqual(t('#2+3 .K 5', brf=True), '2 + 3 = 5')

    def test_rejections(self):
        for text in ('', 'abc', chr(0x2840), c(346), c(2) + c(346),
                     c(1456) + c(2) + c(34), c(12356) + c(2),
                     c(2) + c(46), c(2) + c(1346), c(45) + c(23)):
            with self.subTest(text=text), self.assertRaises(translator.TranslationError):
                t(text)

    def test_size_limit(self):
        with self.assertRaises(translator.TranslationError):
            t(c(2) * 4097)

    def test_nesting_limit(self):
        with self.assertRaises(translator.TranslationError):
            t(c(12356) * 1000 + c(2) + c(23456) * 1000)


if __name__ == '__main__':
    unittest.main()
