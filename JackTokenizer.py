class JackTokenizer:
    """Tokenizes Jack source code into tokens for parsing."""

    KEYWORD = 'KEYWORD'
    SYMBOL = 'SYMBOL'
    IDENTIFIER = 'IDENTIFIER'
    INT_CONST = 'INT_CONST'
    STRING_CONST = 'STRING_CONST'

    def __init__(self, input_file):
        """
        Initializes the tokenizer with the input Jack file.

        Args:
            input_file (str): Path to the .jack file.
        """
        self.input_file = input_file
        self.file_handle = open(input_file, 'r')
        self.content = self.file_handle.read()
        self.file_handle.close()
        self.pos = 0
        self.current_token = None
        self.current_type = None
        self.keywords = {
            'class', 'constructor', 'function', 'method', 'field', 'static',
            'var', 'int', 'char', 'boolean', 'void', 'true', 'false', 'null',
            'this', 'let', 'do', 'if', 'else', 'while', 'return'
        }
        print(f"Tokenizing file: {input_file}")

    def _skip_whitespace_and_comments(self):
        """Skips whitespace and comments in the source content."""
        while self.pos < len(self.content):
            if self.content[self.pos].isspace():
                self.pos += 1
                continue
            if self.content.startswith('//', self.pos):
                while (
                    self.pos < len(self.content)
                    and self.content[self.pos] != '\n'
                ):
                    self.pos += 1
                continue
            if self.content.startswith('/*', self.pos):
                self.pos += 2
                while (
                    self.pos < len(self.content)
                    and not self.content.startswith('*/', self.pos)
                ):
                    self.pos += 1
                if self.pos < len(self.content):
                    self.pos += 2
                continue
            break

    def hasMoreTokens(self):
        """Checks if there are more tokens in the input."""
        self._skip_whitespace_and_comments()
        return self.pos < len(self.content)

    def advance(self):
        """Advances to the next token."""
        if not self.hasMoreTokens():
            return
        self._skip_whitespace_and_comments()
        if self.pos >= len(self.content):
            return
        ch = self.content[self.pos]
        if ch.isdigit():
            start = self.pos
            while (
                self.pos < len(self.content)
                and self.content[self.pos].isdigit()
            ):
                self.pos += 1
            self.current_token = self.content[start:self.pos]
            self.current_type = self.INT_CONST
        elif ch.isalpha() or ch == '_':
            start = self.pos
            while (
                self.pos < len(self.content)
                and (
                    self.content[self.pos].isalnum()
                    or self.content[self.pos] == '_'
                )
            ):
                self.pos += 1
            self.current_token = self.content[start:self.pos]
            if self.current_token in self.keywords:
                self.current_type = self.KEYWORD
            else:
                self.current_type = self.IDENTIFIER
        elif ch == '"':
            start = self.pos
            self.pos += 1  # skip opening "
            while (
                self.pos < len(self.content)
                and self.content[self.pos] != '"'
            ):
                self.pos += 1
            # without quotes
            self.current_token = self.content[start + 1:self.pos]
            self.current_type = self.STRING_CONST
            self.pos += 1  # skip closing "
        elif ch in '{}()[].,;+-*/&|<>=~':
            self.current_token = ch
            self.current_type = self.SYMBOL
            self.pos += 1
        else:
            self.pos += 1
            self.current_token = None
            self.current_type = None

    def peek(self):
        """Peeks at the next token without advancing."""
        saved_pos = self.pos
        saved_token = self.current_token
        saved_type = self.current_type
        self.advance()
        token = self.current_token
        ttype = self.current_type
        self.pos = saved_pos
        self.current_token = saved_token
        self.current_type = saved_type
        return token, ttype

    def tokenType(self):
        """Returns the type of the current token."""
        return self.current_type
