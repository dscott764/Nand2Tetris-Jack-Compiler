class SymbolTable:
    """Manages the symbol table for Jack compilation."""

    def __init__(self):
        """Initializes the symbol table."""
        self.class_table = {}  # For static and field vars: {name: {'type': str, 'kind': str, 'index': int}}
        self.subroutine_table = {}  # For arg and var (local) vars
        self.indices = {'STATIC': 0, 'FIELD': 0, 'ARG': 0, 'VAR': 0}  # Running indices by kind

    def startSubroutine(self):
        """Resets the subroutine scope."""
        self.subroutine_table.clear()
        self.indices['ARG'] = 0
        self.indices['VAR'] = 0

    def define(self, name, type_, kind):
        """
        Defines a new variable of the given name, type, and kind, assigning it a running index.
        kind must be STATIC, FIELD, ARG, or VAR.
        """
        if kind not in self.indices:
            raise ValueError(f"Invalid kind: {kind}")
        
        index = self.indices[kind]
        self.indices[kind] += 1
        
        if kind in ('STATIC', 'FIELD'):
            self.class_table[name] = {'type': type_, 'kind': kind, 'index': index}
        elif kind in ('ARG', 'VAR'):
            self.subroutine_table[name] = {'type': type_, 'kind': kind, 'index': index}

    def varCount(self, kind):
        """Returns the number of variables of the given kind already defined in the current scope."""
        return self.indices.get(kind.upper(), 0)

    def kindOf(self, name):
        """Returns the kind of the named identifier in the current scope (STATIC, FIELD, ARG, VAR, or None)."""
        if name in self.subroutine_table:
            return self.subroutine_table[name]['kind']
        if name in self.class_table:
            return self.class_table[name]['kind']
        return None

    def typeOf(self, name):
        """Returns the type of the named identifier in the current scope."""
        if name in self.subroutine_table:
            return self.subroutine_table[name]['type']
        if name in self.class_table:
            return self.class_table[name]['type']
        return None

    def indexOf(self, name):
        """Returns the index assigned to the named identifier."""
        if name in self.subroutine_table:
            return self.subroutine_table[name]['index']
        if name in self.class_table:
            return self.class_table[name]['index']
        return None

    def dump(self):
        print("Class Scope Symbols:")
        for name, info in self.class_table.items():
            print(f"Name: {name}, Type: {info['type']}, Kind: {info['kind']}, Index: {info['index']}")
        print("\nRunning Indices:")
        print(self.indices)
