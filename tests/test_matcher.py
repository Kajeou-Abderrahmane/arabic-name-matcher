import unittest

from arabic_name_matcher import compare


class SameName(unittest.TestCase):
    def check(self, *pairs):
        for a, b in pairs:
            with self.subTest(a=a, b=b):
                self.assertTrue(compare(a, b).match, compare(a, b))

    def test_french_and_english_spelling(self):
        self.check(("Rachid", "Rashid"), ("Youssef", "Yusuf"))

    def test_prefixes(self):
        self.check(("Benali", "Bin Ali"), ("Abderrahmane", "Abdul Rahman"), ("El Idrissi", "Idrissi"))

    def test_arabic_script(self):
        self.check(("محمد", "Mohamed"), ("رشيد بن علي", "Rachid Benali"))

    def test_word_order(self):
        self.check(("Rachid Benali", "Benali Rachid"))


class DifferentName(unittest.TestCase):
    def check(self, *pairs):
        for a, b in pairs:
            with self.subTest(a=a, b=b):
                self.assertFalse(compare(a, b).match, compare(a, b))

    def test_similar_names(self):
        self.check(("Hassan", "Hussein"), ("Samir", "Samira"), ("Samir", "Samar"))

    def test_same_prefix_is_not_enough(self):
        self.check(("Abdelkader", "Abdelkarim"), ("Benali", "Benomar"))

    def test_one_shared_word_is_not_enough(self):
        self.check(("Mohamed Alami", "Mohamed Alaoui"), ("Rachid", "Rachid Benali"))

    def test_empty_or_unsupported(self):
        self.check(("", "Rachid"), ("Рашид", "Rachid"))


class Behaviour(unittest.TestCase):
    PAIRS = (("Rachid Benali", "Rashid Bin Ali"), ("محمد", "Mahmoud"),
             ("El Kebir", "Lekbir"), ("Fatima Zahra", "Fatimazahra"))

    def test_order_of_arguments_does_not_matter(self):
        for a, b in self.PAIRS:
            self.assertEqual(compare(a, b).score, compare(b, a).score)

    def test_score_range_and_reasons(self):
        for a, b in self.PAIRS:
            result = compare(a, b)
            self.assertTrue(0 <= result.score <= 1)
            self.assertTrue(result.reasons)

    def test_identical_names_score_one(self):
        for name in ("Rachid Benali", "محمد", "Abdelkader El Fassi"):
            self.assertEqual(compare(name, name).score, 1.0)


if __name__ == "__main__":
    unittest.main()
