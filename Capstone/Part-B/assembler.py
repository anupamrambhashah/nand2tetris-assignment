import os
import re
import sys


DEST = {
    "": "000",
    "M": "001",
    "D": "010",
    "DM": "011",
    "A": "100",
    "AM": "101",
    "AD": "110",
    "ADM": "111",
}

COMP = {
    "0": "0101010",
    "1": "0111111",
    "-1": "0111010",
    "D": "0001100",
    "A": "0110000",
    "M": "1110000",
    "!D": "0001101",
    "!A": "0110001",
    "!M": "1110001",
    "-D": "0001111",
    "-A": "0110011",
    "-M": "1110011",
    "D+1": "0011111",
    "A+1": "0110111",
    "M+1": "1110111",
    "D-1": "0001110",
    "A-1": "0110010",
    "M-1": "1110010",
    "D+A": "0000010",
    "D+M": "1000010",
    "D-A": "0010011",
    "D-M": "1010011",
    "A-D": "0000111",
    "M-D": "1000111",
    "D&A": "0000000",
    "D&M": "1000000",
    "D|A": "0010101",
    "D|M": "1010101",
}

JUMP = {
    "": "000",
    "JGT": "001",
    "JEQ": "010",
    "JGE": "011",
    "JLT": "100",
    "JNE": "101",
    "JLE": "110",
    "JMP": "111",
}

PREDEFINED_SYMBOLS = {
    "SP": 0,
    "LCL": 1,
    "ARG": 2,
    "THIS": 3,
    "THAT": 4,
    "SCREEN": 16384,
    "KBD": 24576,
}
PREDEFINED_SYMBOLS.update({f"R{index}": index for index in range(16)})

SYMBOL_PATTERN = re.compile(r"^[A-Za-z_.$:][A-Za-z0-9_.$:]*$")
DECIMAL_PATTERN = re.compile(r"^[0-9]+$")
MAX_ADDRESS = 32767


class AssemblyError(ValueError):
    """An assembly source error with its original source line."""


def clean_lines(filename):
    """Return non-empty, comment-free source lines with original line numbers."""
    instructions = []
    with open(filename, "r", encoding="utf-8-sig") as source:
        for line_number, source_line in enumerate(source, start=1):
            instruction = source_line.split("//", 1)[0].strip()
            if instruction:
                instructions.append((line_number, instruction))
    return instructions


def valid_symbol(symbol):
    return SYMBOL_PATTERN.fullmatch(symbol) is not None


def first_pass(instructions):
    symbols = PREDEFINED_SYMBOLS.copy()
    rom_address = 0

    for line_number, instruction in instructions:
        if "(" in instruction or ")" in instruction:
            match = re.fullmatch(r"\(([^()]*)\)", instruction)
            if match is None:
                raise AssemblyError(
                    f"Line {line_number}: invalid label syntax '{instruction}'"
                )

            label = match.group(1).strip()
            if not valid_symbol(label):
                raise AssemblyError(
                    f"Line {line_number}: invalid label '{label}'"
                )
            if label in symbols:
                raise AssemblyError(
                    f"Line {line_number}: duplicate or reserved label '{label}'"
                )
            if rom_address > MAX_ADDRESS:
                raise AssemblyError(
                    f"Line {line_number}: label address exceeds {MAX_ADDRESS}"
                )
            symbols[label] = rom_address
        else:
            if rom_address > MAX_ADDRESS:
                raise AssemblyError(
                    f"Line {line_number}: program exceeds the 15-bit ROM address range"
                )
            rom_address += 1

    return symbols


def normalize_destination(destination, line_number):
    if not destination or any(register not in "ADM" for register in destination):
        raise AssemblyError(
            f"Line {line_number}: invalid destination '{destination}'"
        )
    if len(set(destination)) != len(destination):
        raise AssemblyError(
            f"Line {line_number}: invalid destination '{destination}'"
        )

    # Sort into one spelling per A/D/M bit combination, accepting all permutations.
    canonical = "".join(register for register in "ADM" if register in destination)
    if canonical not in DEST:
        raise AssemblyError(
            f"Line {line_number}: invalid destination '{destination}'"
        )
    return canonical


def assemble_c_instruction(instruction, line_number):
    if instruction.count("=") > 1:
        raise AssemblyError(f"Line {line_number}: invalid destination syntax")

    destination = ""
    computation_and_jump = instruction
    if "=" in instruction:
        destination_text, computation_and_jump = instruction.split("=", 1)
        destination_text = destination_text.strip()
        computation_and_jump = computation_and_jump.strip()
        if not destination_text:
            raise AssemblyError(f"Line {line_number}: missing destination")
        destination = normalize_destination(destination_text, line_number)

    if computation_and_jump.count(";") > 1:
        raise AssemblyError(f"Line {line_number}: invalid jump syntax")

    computation = computation_and_jump
    jump = ""
    if ";" in computation_and_jump:
        computation, jump = computation_and_jump.split(";", 1)
        computation = computation.strip()
        jump = jump.strip()
        if not jump:
            raise AssemblyError(f"Line {line_number}: missing jump mnemonic")

    if not computation:
        raise AssemblyError(f"Line {line_number}: missing computation")
    if computation not in COMP:
        raise AssemblyError(
            f"Line {line_number}: invalid computation '{computation}'"
        )
    if jump not in JUMP:
        raise AssemblyError(f"Line {line_number}: invalid jump '{jump}'")

    return "111" + COMP[computation] + DEST[destination] + JUMP[jump]


def second_pass(instructions, symbols):
    machine_code = []
    next_variable_address = 16

    for line_number, instruction in instructions:
        if instruction.startswith("(") and instruction.endswith(")"):
            continue

        if instruction.startswith("@"):
            operand = instruction[1:].strip()
            if not operand:
                raise AssemblyError(f"Line {line_number}: empty A-instruction")

            if DECIMAL_PATTERN.fullmatch(operand):
                address = int(operand)
            else:
                if not valid_symbol(operand):
                    raise AssemblyError(
                        f"Line {line_number}: invalid symbol '{operand}'"
                    )
                if operand not in symbols:
                    if next_variable_address > MAX_ADDRESS:
                        raise AssemblyError(
                            f"Line {line_number}: no RAM addresses remain for variables"
                        )
                    symbols[operand] = next_variable_address
                    next_variable_address += 1
                address = symbols[operand]

            if address > MAX_ADDRESS:
                raise AssemblyError(
                    f"Line {line_number}: address {address} is outside 0..{MAX_ADDRESS}"
                )
            binary = format(address, "016b")
        else:
            binary = assemble_c_instruction(instruction, line_number)

        machine_code.append(binary)

    return machine_code, symbols


def save_machine_code(output_file, machine_code):
    with open(output_file, "w", encoding="ascii", newline="\n") as output:
        for instruction in machine_code:
            if len(instruction) != 16 or set(instruction) - {"0", "1"}:
                raise AssemblyError("Internal error: generated instruction is not 16-bit binary")
            output.write(instruction + "\n")


def save_symbols(symbol_file, symbols):
    with open(symbol_file, "w", encoding="utf-8", newline="\n") as output:
        for symbol, address in sorted(symbols.items()):
            output.write(f"{symbol} = {address}\n")


def assemble(input_file):
    instructions = clean_lines(input_file)
    symbols = first_pass(instructions)
    machine_code, symbols = second_pass(instructions, symbols)

    output_file = os.path.splitext(input_file)[0] + ".hack"
    symbol_file = os.path.join(os.path.dirname(input_file), "symbols.txt")
    save_machine_code(output_file, machine_code)
    save_symbols(symbol_file, symbols)

    print(f"Assembled {input_file}")
    print(f"Machine code: {output_file}")
    print(f"Symbol table: {symbol_file}")
    print(f"Instructions: {len(machine_code)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python assembler.py <file.asm>", file=sys.stderr)
        sys.exit(2)

    try:
        assemble(sys.argv[1])
    except (AssemblyError, OSError, UnicodeError) as error:
        print(f"ASSEMBLER ERROR: {error}", file=sys.stderr)
        sys.exit(1)
