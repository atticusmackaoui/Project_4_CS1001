import sys
import build_data
import data
import hw3

fields = (
    "Education.Bachelor's Degree or Higher",
    "Education.High School or Higher",
    "Ethnicities.American Indian and Alaska Native Alone",
    "Ethnicities.Asian Alone",
    "Ethnicities.Black Alone",
    "Ethnicities.Hispanic or Latino",
    "Ethnicities.Native Hawaiian and Other Pacific Islander Alone",
    "Ethnicities.Two or More Races",
    "Ethnicities.White Alone",
    "Ethnicities.White Alone, not Hispanic or Latino",
    "Income.Persons Below Poverty Level",
)


class OperationError(ValueError):
    """Line in operations file is incorrect"""


# Purpose: change text to a float
# Input: stripped str
# Output: float
# Raises: OperationError if text is not a number
def parse_number(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        raise OperationError(f"invalid number '{text}'")


# Purpose: check that text is one of the supported field names
# Input: stripped str
# Output: the same string
# Raises: OperationError if the field is unsupported
def parse_field(text: str) -> str:
    if text not in fields:
        raise OperationError(f"unsupported field '{text}'")
    return text


# Purpose: check that a state was given
# Input: stripped str
# Output: the same string
# Raises: OperationError if text is empty
def parse_state(text: str) -> str:
    if text == "":
        raise OperationError("missing state abbreviation")
    return text


# Purpose: parse one line of an operations file
# Input: str such as "filter-gt:Education.High School or Higher:60"
# Output: operation name and a list of its args (numbers are floats)
# Raises: OperationError for an unknown operation, wrong arg count, invalid number, missing state, or unsupported field
def parse_operation(line: str) -> tuple[str, list[str | float]]:
    parts = line.strip().split(":")
    for i in range(len(parts)):
        parts[i] = parts[i].strip()
    name = parts[0]
    raw_args = parts[1:]

    if name == "display" or name == "population-total":
        if len(raw_args) != 0:
            raise OperationError(f"'{name}' expects 0 argument(s), got {len(raw_args)}")
        return name, []
    elif name == "filter-state":
        if len(raw_args) == 0:
            raise OperationError("missing state abbreviation")
        if len(raw_args) != 1:
            raise OperationError(f"'{name}' expects 1 argument(s), got {len(raw_args)}")
        return name, [parse_state(raw_args[0])]
    elif name == "filter-gt" or name == "filter-lt":
        if len(raw_args) != 2:
            raise OperationError(f"'{name}' expects 2 argument(s), got {len(raw_args)}")
        field = parse_field(raw_args[0])
        number = parse_number(raw_args[1])
        return name, [field, number]
    elif name == "population" or name == "percent":
        if len(raw_args) != 1:
            raise OperationError(f"'{name}' expects 1 argument(s), got {len(raw_args)}")
        return name, [parse_field(raw_args[0])]
    else:
        raise OperationError(f"unknown operation '{name}'")


# Purpose: read the operations file into a list of lines
# Input: filepath
# Output: list of lines
# Raises: OSError if the file can't be opened
def read_lines(path: str) -> list[str]:
    with open(path, "r") as f:
        return f.readlines()


# Purpose: describe a county
# Input: CountyDemographics object
# Output: str with the name, state, and all of the info
def format_county(county: data.CountyDemographics) -> str:
    result = f"{county.county}, {county.state}\n"
    result += "  Age:\n"
    for key in county.age:
        result += f"    {key}: {county.age[key]}\n"
    result += "  Education:\n"
    for key in county.education:
        result += f"    {key}: {county.education[key]}\n"
    result += "  Ethnicities:\n"
    for key in county.ethnicities:
        result += f"    {key}: {county.ethnicities[key]}\n"
    result += "  Income:\n"
    for key in county.income:
        result += f"    {key}: {county.income[key]}\n"
    result += "  Population:\n"
    for key in county.population:
        result += f"    {key}: {county.population[key]}\n"
    return result.rstrip("\n")


# Purpose: split a supported field name into its section and key
# Input: str such as "Education.High School or Higher"
# Output: (section, key) tuple, like ("Education", "High School or Higher")
def split_field(field: str) -> tuple[str, str]:
    pieces = field.split(".", 1)
    return pieces[0], pieces[1]


# Purpose: filter counties by a threshold
# Input: counties, field, number to compare to, True for greater than or False for less than
# Output: new list of the matching counties
def filter_by_field(counties: list[data.CountyDemographics], field: str,
                    number: float, greater: bool) -> list[data.CountyDemographics]:
    section, key = split_field(field)
    if section == "Education":
        if greater:
            return hw3.education_greater_than(counties, key, number)
        else:
            return hw3.education_less_than(counties, key, number)
    elif section == "Ethnicities":
        if greater:
            return hw3.ethnicity_greater_than(counties, key, number)
        else:
            return hw3.ethnicity_less_than(counties, key, number)
    else:
        if greater:
            return hw3.below_poverty_level_greater_than(counties, number)
        else:
            return hw3.below_poverty_level_less_than(counties, number)


# Purpose: estimate the 2014 subpopulation for a field
# Input: counties, field
# Output: estimated subpopulation
def population_for_field(counties: list[data.CountyDemographics], field: str) -> float:
    section, key = split_field(field)
    if section == "Education":
        return hw3.population_by_education(counties, key)
    elif section == "Ethnicities":
        return hw3.population_by_ethnicity(counties, key)
    else:
        return hw3.population_below_poverty_level(counties)


# Purpose: compute the population weighted percentage for a field
# Input: counties, field
# Output: percent
# Raises: OperationError if the total population is 0
def percent_for_field(counties: list[data.CountyDemographics], field: str) -> float:
    if hw3.population_total(counties) == 0:
        raise OperationError("total population is zero; percentage is undefined")
    section, key = split_field(field)
    if section == "Education":
        return hw3.percent_by_education(counties, key)
    elif section == "Ethnicities":
        return hw3.percent_by_ethnicity(counties, key)
    else:
        return hw3.percent_below_poverty_level(counties)


# Purpose: run one parsed operation on the current list of counties
# Input: counties, operation name, args
# Output: the counties list (new one if the operation was a filter)
# Raises: OperationError if percent_for_field fails
def execute(counties: list[data.CountyDemographics], name: str,
            args: list[str | float]) -> list[data.CountyDemographics]:
    if name == "display":
        for county in counties:
            print(format_county(county))
    elif name == "filter-state":
        counties = hw3.filter_by_state(counties, args[0])
        print(f"Filter: state == {args[0]} ({len(counties)} entries)")
    elif name == "filter-gt":
        counties = filter_by_field(counties, args[0], args[1], True)
        print(f"Filter: {args[0]} gt {args[1]} ({len(counties)} entries)")
    elif name == "filter-lt":
        counties = filter_by_field(counties, args[0], args[1], False)
        print(f"Filter: {args[0]} lt {args[1]} ({len(counties)} entries)")
    elif name == "population-total":
        print(f"2014 population: {hw3.population_total(counties)}")
    elif name == "population":
        print(f"2014 {args[0]} population: {population_for_field(counties, args[0])}")
    elif name == "percent":
        print(f"2014 {args[0]} percentage: {percent_for_field(counties, args[0])}")
    return counties


# Purpose: read the operations file named on the command line and run each line
# Input: none (uses sys.argv)
# Output: none, prints results
def main() -> None:
    if len(sys.argv) != 2:
        print("Expected one argument")
        sys.exit(1)

    path = sys.argv[1]
    try:
        lines = read_lines(path)
    except OSError as e:
        print(f"cannot open '{path}' {e}")
        sys.exit(1)

    counties = build_data.get_data()
    print(f"{len(counties)} entries")

    line_number = 1
    for line in lines:
        if line.strip() != "":
            try:
                name, args = parse_operation(line)
                counties = execute(counties, name, args)
            except OperationError as e:
                print(f"Error on line {line_number}: {e}")
        line_number += 1


if __name__ == "__main__":
    main()