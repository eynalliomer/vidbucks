import unittest
from . import _path  # noqa: F401
import brain_text as BT


class Meaning(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(BT.meaning("Fiyatlar yüzde kırk arttı."), "number")
        self.assertEqual(BT.meaning("Sales rose 73% last year."), "number")

    def test_time(self):
        self.assertEqual(BT.meaning("In 1898 the bridge collapsed."), "time")
        self.assertEqual(BT.meaning("Osmanlı döneminde kahve evleri açıldı."), "time")

    def test_compare(self):
        self.assertEqual(BT.meaning("Bu yöntem eskisinden daha hızlı."), "compare")
        self.assertEqual(BT.meaning("Paris versus London: which costs more?"), "compare")

    def test_quote_and_turn(self):
        self.assertEqual(BT.meaning('"Asla pes etme" dedi.'), "quote")
        self.assertEqual(BT.meaning("Ama hiçbir şey göründüğü gibi değildi."), "turn")

    def test_spoken_year_is_time(self):
        self.assertEqual(BT.meaning("Bin sekiz yüz doksan sekizde polonyumu keşfettiler."), "time")
        self.assertEqual(BT.meaning("In nineteen ninety eight it closed."), "time")

    def test_short_item_pair_is_list(self):
        self.assertEqual(BT.meaning("İlk yardım seti ve düzenli kullandığınız ilaçlar."), "list")
        self.assertEqual(BT.meaning("Kimlik fotokopileri ve biraz nakit."), "list")

    def test_place(self):
        self.assertEqual(BT.meaning("İstanbul'da, Galata Kulesi'nin dibinde başladı."), "place")


class Similarity(unittest.TestCase):
    A = ["Kahve Osmanlı'ya 1555'te geldi.", "İlk kahvehane İstanbul'da açıldı.", "Fincan başına bir kaşık kahve."]
    B = ["Çay Rize'de 1940'larda yaygınlaştı.", "İlk çay bahçesi Rize'de açıldı.", "Bardak başına bir kaşık çay."]
    C = ["Quantum computers use qubits.", "Superposition lets them test many states.", "Error rates are still high."]

    def test_identity(self):
        self.assertAlmostEqual(BT.content_sim(BT.content_vector(self.A), BT.content_vector(self.A)), 1.0, places=3)

    def test_related_beats_unrelated(self):
        a, b, c = (BT.content_vector(x) for x in (self.A, self.B, self.C))
        self.assertGreater(BT.content_sim(a, b), BT.content_sim(a, c))
        self.assertLess(BT.content_sim(a, c), 0.3)


if __name__ == "__main__":
    unittest.main()
