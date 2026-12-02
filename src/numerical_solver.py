
import sympy as sp


def solve_ohms_law(voltage=None, current=None, resistance=None):

    # Define symbols
    V, I, R = sp.symbols("V I R")

    # Count the known values
    known_values = {
        "V": voltage,
        "I": current,
        "R": resistance
    }

    known_count = sum(
        value is not None
        for value in known_values.values()
    )

    if known_count != 2:
        return "Please provide exactly two known values."

    # Create Ohm's law equation
    equation = sp.Eq(V, I * R)

    # Substitute known values
    substitutions = {}

    if voltage is not None:
        substitutions[V] = voltage

    if current is not None:
        substitutions[I] = current

    if resistance is not None:
        substitutions[R] = resistance

    # Find the unknown variable
    unknown = next(
        symbol
        for symbol in [V, I, R]
        if symbol not in substitutions
    )

    # Solve using SymPy
    result = sp.solve(
        equation.subs(substitutions),
        unknown
    )

    if not result:
        return "Unable to calculate the result."

    answer = result[0]

    return {
        "unknown": str(unknown),
        "formula": "V = I × R",
        "substitutions": {
            str(key): value
            for key, value in substitutions.items()
        },
        "answer": answer,
        "decimal_answer": float(answer)
    }

import re

def extract_values(question):
    question = question.lower().replace("ω", "ohm").replace("Ω", "ohm")

    values = {
        "voltage": None,
        "current": None,
        "resistance": None
    }

    # Extract voltage
    voltage = re.search(r'(\d+(?:\.\d+)?)\s*(?:volts?|v)\b', question)
    if voltage:
        values["voltage"] = float(voltage.group(1))

    # Extract current
    current = re.search(
        r'(\d+(?:\.\d+)?)\s*(ma|milliamps?|milliamperes?|amps?|amperes?|a)\b',
        question
    )
    if current:
        number = float(current.group(1))
        unit = current.group(2)

        if unit.startswith("m"):
            number /= 1000

        values["current"] = number

    # Extract resistance
    resistance = re.search(
        r'(\d+(?:\.\d+)?)\s*(kohm|kiloohms?|ohms?)\b',
        question
    )
    if resistance:
        number = float(resistance.group(1))
        unit = resistance.group(2)

        if unit.startswith("k"):
            number *= 1000

        values["resistance"] = number

    return values


def solve_question(question):
    values = extract_values(question)

    known_count = sum(value is not None for value in values.values())

    if known_count != 2:
        return (
            "I could identify these values: "
            f"{values}. Please provide exactly two known values "
            "for this Ohm's law solver."
        )

    return solve_ohms_law(**values)



if __name__ == "__main__":

    question = (
        "A circuit has a voltage of 12 V "
        "and resistance of 4 ohms. Calculate the current."
    )

    print("Question:", question)

    result = solve_question(question)

    print("\nNumerical Solution")
    print("----------------------")

    if isinstance(result, dict):
        print("Formula:", result["formula"])
        print("Unknown:", result["unknown"])
        print("Substitutions:", result["substitutions"])
        print("Exact Answer:", result["answer"])
        print("Decimal Answer:", result["decimal_answer"])
    else:
        print(result)
