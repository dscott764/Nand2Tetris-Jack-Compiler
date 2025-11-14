# JackAnalyzer.py
import os
import sys

from CompilationEngine import CompilationEngine
from JackTokenizer import JackTokenizer


def main():
    if len(sys.argv) < 2:
        print("Usage: python JackAnalyzer.py source")
        print("where source is a .jack file or "
              "a directory containing .jack files.")
        sys.exit(1)

    source = sys.argv[1]
    jack_files = get_jack_files(source)

    if not jack_files:
        print("No .jack files found.")
        sys.exit(0)

    for jack_file in jack_files:
        tokenizer = JackTokenizer(jack_file)
        xml_file = jack_file[:-5] + '.xml'
        engine = CompilationEngine(tokenizer, xml_file)
        engine.compileClass()
        print(f"Processed file: {jack_file} (output: {xml_file})")


def get_jack_files(source):
    jack_files = []
    source = os.path.normpath(source)

    if os.path.isfile(source):
        if source.endswith('.jack'):
            jack_files.append(source)
        else:
            print(f"Error: {source} is not a .jack file.")
            sys.exit(1)
    elif os.path.isdir(source):
        for filename in os.listdir(source):
            if filename.endswith('.jack'):
                jack_files.append(os.path.join(source, filename))
    else:
        print(f"Error: {source} is not a valid file or directory.")
        sys.exit(1)

    return jack_files


if __name__ == "__main__":
    main()
