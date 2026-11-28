import unittest

from gps_nmea import (
    decimal_degrees_to_nmea,
    iter_nmea_lines,
    make_sentence,
    parse_nmea_coordinate,
    parse_position,
    split_into_chunks,
    validate_sentence,
)


class GpsNmeaTest(unittest.TestCase):
    def setUp(self) -> None:
        self.payload = (
            "GNRMC,123519.00,A,2333.0312,S,04637.99848,W,0.05,31.66,231126,,,A"
        )
        self.sentence = make_sentence(self.payload)

    def test_round_trip_coordinates(self) -> None:
        latitude = parse_nmea_coordinate("2333.0312", "S", 2)
        longitude = parse_nmea_coordinate("04637.99848", "W", 3)

        self.assertAlmostEqual(latitude, -23.55052)
        self.assertAlmostEqual(longitude, -46.633308)
        self.assertEqual(
            decimal_degrees_to_nmea(latitude, latitude=True),
            ("2333.031200", "S"),
        )
        self.assertEqual(
            decimal_degrees_to_nmea(longitude, latitude=False),
            ("04637.998480", "W"),
        )

    def test_fragmented_stream(self) -> None:
        chunks = split_into_chunks(self.sentence + self.sentence, [1, 4, 17, 2])
        lines = list(iter_nmea_lines(chunks))

        self.assertEqual(len(lines), 2)
        self.assertEqual(parse_position(lines[0]).sentence_type, "RMC")

    def test_invalid_checksum_is_rejected(self) -> None:
        corrupted = bytearray(self.sentence)
        corrupted[10] = ord("9")

        with self.assertRaisesRegex(ValueError, "checksum incorreto"):
            validate_sentence(bytes(corrupted[:-2]))

    def test_invalid_fix_is_rejected(self) -> None:
        invalid = make_sentence(
            "GNRMC,123519.00,V,2333.0312,S,04637.99848,W,0.05,31.66,231126,,,N"
        )

        with self.assertRaisesRegex(ValueError, "posição são inválidos"):
            parse_position(bytes(invalid[:-2]))


if __name__ == "__main__":
    unittest.main()
