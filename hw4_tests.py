import unittest

import data
import hw3
import hw4
from hw3_tests import reduced_data, full_data

# reduced_data
# 0 Autauga AL, 1 Crawford AR, 2 San Luis Obispo CA, 3 Yolo CA,
# 4 Butte ID, 5 Pettis MO, 6 Weston WY

hs = "Education.High School or Higher"
bach = "Education.Bachelor's Degree or Higher"
asian = "Ethnicities.Asian Alone"
hispanic = "Ethnicities.Hispanic or Latino"
poverty = "Income.Persons Below Poverty Level"


def make_zero_population_county() -> data.CountyDemographics:
    src = reduced_data[0]
    return data.CountyDemographics(
        dict(src.age), src.county, dict(src.education),
        dict(src.ethnicities), dict(src.income),
        {"2010 Population": 0, "2014 Population": 0,
         "Population Percent Change": 0.0, "Population per Square Mile": 0.0},
        src.state)


class TestSchema(unittest.TestCase):
    def test_every_supported_field_exists_in_real_records(self):
        for field in hw4.fields:
            section, key = hw4.split_field(field)
            for county in (reduced_data[0], full_data[0]):
                self.assertIn(key, getattr(county, section.lower()))

    def test_median_income_is_unsupported(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_field("Income.Median Household Income")


class TestParseNumber(unittest.TestCase):
    def test_integer_text(self):
        self.assertEqual(hw4.parse_number("60"), 60.0)

    def test_decimal_text(self):
        self.assertAlmostEqual(hw4.parse_number("12.5"), 12.5)

    def test_not_a_number(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_number("abc")


class TestParseField(unittest.TestCase):
    def test_supported(self):
        self.assertEqual(hw4.parse_field(hs), hs)

    def test_field_with_comma(self):
        f = "Ethnicities.White Alone, not Hispanic or Latino"
        self.assertEqual(hw4.parse_field(f), f)

    def test_unsupported(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_field("Income.Per Capita Income")

    def test_case_sensitive(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_field("education.high school or higher")


class TestParseState(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(hw4.parse_state("CA"), "CA")

    def test_unmatched_state_still_valid(self):
        self.assertEqual(hw4.parse_state("ZZ"), "ZZ")

    def test_empty(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_state("")


class TestParseOperation(unittest.TestCase):
    def test_display(self):
        self.assertEqual(hw4.parse_operation("display"), ("display", []))

    def test_whitespace_stripped(self):
        self.assertEqual(hw4.parse_operation("  filter-state : CA  \n"), ("filter-state", ["CA"]))

    def test_filter_gt_converts_float_and_keeps_spaces(self):
        self.assertEqual(hw4.parse_operation("filter-gt:Education.Bachelor's Degree or Higher:60"), ("filter-gt", ["Education.Bachelor's Degree or Higher", 60.0]))

    def test_unknown_operation(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_operation("sort:Asian Alone")

    def test_extra_argument(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_operation("display:now")

    def test_missing_argument(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_operation("filter-gt:" + hs)

    def test_bad_number(self):
        with self.assertRaises(hw4.OperationError):
            hw4.parse_operation("filter-lt:" +asian + ":lots")

    def test_missing_state_forms(self):
        for line in ("filter-state", "filter-state:", "filter-state:   "):
            with self.assertRaises(hw4.OperationError):
                hw4.parse_operation(line)


class TestSplitField(unittest.TestCase):
    def test_education(self):
        self.assertEqual(hw4.split_field(hs), ("Education", "High School or Higher"))

    def test_key_with_comma(self):
        self.assertEqual(hw4.split_field("Ethnicities.White Alone, not Hispanic or Latino"), ("Ethnicities", "White Alone, not Hispanic or Latino"))

    def test_poverty(self):
        self.assertEqual(hw4.split_field(poverty), ("Income", "Persons Below Poverty Level"))


class TestFilterByField(unittest.TestCase):
    def test_gt_is_strict(self):
        # Autauga is exactly 85.6, so it is excluded
        self.assertEqual(hw4.filter_by_field(reduced_data, hs, 85.6, True),[reduced_data[2], reduced_data[4], reduced_data[6]])

    def test_lt_is_strict(self):
        self.assertEqual(hw4.filter_by_field(reduced_data, hs, 85.6, False),[reduced_data[1], reduced_data[3], reduced_data[5]])

    def test_ethnicity_strict(self):
        self.assertEqual(hw4.filter_by_field(reduced_data, hispanic, 22.0, True),[reduced_data[3]])
        self.assertEqual(hw4.filter_by_field(reduced_data, hispanic, 22.0, False),[reduced_data[i] for i in (0, 1, 4, 5, 6)])

    def test_poverty_strict(self):
        self.assertEqual(hw4.filter_by_field(reduced_data, poverty, 14.3, True),[reduced_data[i] for i in (1, 3, 4, 5)])
        self.assertEqual(hw4.filter_by_field(reduced_data, poverty, 14.3, False),[reduced_data[0], reduced_data[6]])

    def test_chained(self):
        ca = hw3.filter_by_state(reduced_data, "CA")
        step = hw4.filter_by_field(ca, hs, 85.0, True)
        self.assertEqual(step, [reduced_data[2]])

    def test_empty_result_and_empty_input(self):
        self.assertEqual(hw4.filter_by_field(reduced_data, bach, 99.0, True), [])
        self.assertEqual(hw4.filter_by_field([], hs, 0.0, True), [])

    def test_original_list_unchanged(self):
        before = list(reduced_data)
        hw4.filter_by_field(reduced_data, hs, 85.6, True)
        self.assertEqual(reduced_data, before)


class TestPopulationForField(unittest.TestCase):
    def test_education_single(self):
        self.assertAlmostEqual(hw4.population_for_field([reduced_data[2]], hs),279083 * 89.6 / 100)

    def test_ethnicity_two_counties(self):
        expected = 279083 * 3.8 / 100 + 207590 * 13.8 / 100
        self.assertAlmostEqual(hw4.population_for_field(reduced_data[2:4], asian), expected)

    def test_poverty_two_counties(self):
        expected = 279083 * 14.3 / 100 + 207590 * 19.1 / 100
        self.assertAlmostEqual(hw4.population_for_field(reduced_data[2:4], poverty), expected)

    def test_empty(self):
        self.assertEqual(hw4.population_for_field([], hs), 0)


class TestPercentForField(unittest.TestCase):
    def test_single_county_equals_its_percentage(self):
        self.assertAlmostEqual(hw4.percent_for_field([reduced_data[2]], bach), 31.5)

    def test_weighted_not_averaged(self):
        expected = ((279083 * 14.3 / 100 + 207590 * 19.1 / 100)/ (279083 + 207590) * 100)
        actual = hw4.percent_for_field(reduced_data[2:4], poverty)
        self.assertAlmostEqual(actual, expected)
        self.assertNotAlmostEqual(actual, 16.7, places=1)

    def test_zero_population_raises(self):
        with self.assertRaises(hw4.OperationError):hw4.percent_for_field([make_zero_population_county()], poverty)

    def test_empty_list_raises(self):
        with self.assertRaises(hw4.OperationError):hw4.percent_for_field([], asian)


class TestFormatCounty(unittest.TestCase):
    def test_contains_name_and_state(self):
        text = hw4.format_county(reduced_data[2])
        self.assertIn("San Luis Obispo County", text)
        self.assertIn("CA", text)

    def test_contains_demographics(self):
        text = hw4.format_county(reduced_data[2])
        self.assertIn("High School or Higher: 89.6", text)
        self.assertIn("2014 Population: 279083", text)


class TestWithFullData(unittest.TestCase):
    def test_gt_lt_and_equal_partition_the_dataset(self):
        gt = hw4.filter_by_field(full_data, hs, 80.0, True)
        lt = hw4.filter_by_field(full_data, hs, 80.0, False)
        equal = [c for c in full_data if c.education["High School or Higher"] == 80.0]
        self.assertEqual(len(gt) + len(lt) + len(equal), len(full_data))

    def test_every_percent_is_between_0_and_100(self):
        for field in hw4.fields:
            pct = hw4.percent_for_field(full_data, field)
            self.assertGreaterEqual(pct, 0)
            self.assertLessEqual(pct, 100)

    def test_california_chain(self):
        ca = hw3.filter_by_state(full_data, "CA")
        self.assertEqual(len(ca), 58)
        later = hw4.filter_by_field(ca, bach, 40.0, True)
        self.assertLessEqual(len(later), len(ca))

    def test_full_data_not_modified_by_filtering(self):
        before = len(full_data)
        hw4.filter_by_field(full_data, poverty, 15.0, True)
        self.assertEqual(len(full_data), before)


if __name__ == "__main__":
    unittest.main()