# CompilationEngine.py
def xml_escape(s):
    """Escapes special characters for XML output."""
    return s.replace('&', '&amp;').replace('<', '&lt;').replace(
        '>', '&gt;'
    ).replace('"', '&quot;')


class CompilationEngine:
    """Compiles Jack code into XML parse tree."""

    def __init__(self, tokenizer, output_file):
        """
        Initializes the compilation engine.

        Args:
            tokenizer (JackTokenizer): The tokenizer instance.
            output_file (str): Path to the output .xml file.
        """
        self.tokenizer = tokenizer
        self.output_file = output_file
        self.xml = open(output_file, 'w')
        self.indent_level = 0
        print(f"CompilationEngine constructed for output: {output_file}")

    def write(self, line):
        """Writes an indented line to the XML output."""
        indent = '  ' * self.indent_level
        self.xml.write(indent + line + '\n')

    def _eat(self, expected=None, token_type=None):
        """Consumes and writes the next token, with optional checks."""
        if not self.tokenizer.hasMoreTokens():
            raise Exception("Unexpected end of tokens")
        self.tokenizer.advance()
        current = self.tokenizer.current_token
        ttype = self.tokenizer.tokenType()

        if expected and current != expected:
            raise Exception(f"Expected '{expected}', got '{current}'")
        if token_type and ttype != token_type:
            raise Exception(
                f"Expected token type {token_type}, "
                f"got {ttype} ('{current}')"
            )

        if ttype == self.tokenizer.KEYWORD:
            self.write(f'<keyword> {current} </keyword>')
        elif ttype == self.tokenizer.SYMBOL:
            self.write(f'<symbol> {xml_escape(current)} </symbol>')
        elif ttype == self.tokenizer.IDENTIFIER:
            self.write(f'<identifier> {current} </identifier>')
        elif ttype == self.tokenizer.INT_CONST:
            self.write(f'<integerConstant> {current} </integerConstant>')
        elif ttype == self.tokenizer.STRING_CONST:
            self.write(f'<stringConstant> {current} </stringConstant>')
        else:
            raise Exception(f"Unknown token type: {ttype}")

    def _compile_type(self):
        """Compiles a type (keyword or identifier)."""
        self.tokenizer.advance()
        ttype = self.tokenizer.tokenType()
        current = self.tokenizer.current_token
        if ttype == self.tokenizer.KEYWORD and current in [
            'int', 'char', 'boolean', 'void'
        ]:
            self.write(f'<keyword> {current} </keyword>')
        elif ttype == self.tokenizer.IDENTIFIER:
            self.write(f'<identifier> {current} </identifier>')
        else:
            raise Exception(
                f"Expected type (keyword or identifier), got {ttype} "
                f"('{current}')"
            )

    def _compile_var_name_list(self):
        """
        Compiles a comma-separated list of varNames, starting with the first.
        """
        self._eat(token_type=self.tokenizer.IDENTIFIER)
        while True:
            token, ttype = self.tokenizer.peek()
            if token != ',':
                break
            self._eat(',', self.tokenizer.SYMBOL)
            self._eat(token_type=self.tokenizer.IDENTIFIER)

    def _is_next_token(self, tokens):
        token, ttype = self.tokenizer.peek()
        return ttype == self.tokenizer.KEYWORD and token in tokens

    def compileClass(self):
        """Compiles a complete class."""
        self.write('<class>')
        self.indent_level += 1

        self._eat('class', self.tokenizer.KEYWORD)
        self._eat(token_type=self.tokenizer.IDENTIFIER)
        self._eat('{', self.tokenizer.SYMBOL)

        while self._is_next_token(['static', 'field']):
            self.compileClassVarDec()

        while self._is_next_token(['constructor', 'function', 'method']):
            self.compileSubroutine()

        self._eat('}', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</class>')

        self.xml.close()

    def compileClassVarDec(self):
        """Compiles a static or field declaration."""
        self.write('<classVarDec>')
        self.indent_level += 1

        self._eat(token_type=self.tokenizer.KEYWORD)

        self._compile_type()
        self._compile_var_name_list()
        self._eat(';', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</classVarDec>')

    def compileSubroutine(self):
        """Compiles a subroutine (constructor, function, or method)."""
        self.write('<subroutineDec>')
        self.indent_level += 1

        self._eat(token_type=self.tokenizer.KEYWORD)

        self._compile_type()

        self._eat(token_type=self.tokenizer.IDENTIFIER)
        self._eat('(', self.tokenizer.SYMBOL)
        self.compileParameterList()
        self._eat(')', self.tokenizer.SYMBOL)
        self.compileSubroutineBody()

        self.indent_level -= 1
        self.write('</subroutineDec>')

    def compileParameterList(self):
        """Compiles a (possibly empty) parameter list."""
        self.write('<parameterList>')
        self.indent_level += 1

        if not self.tokenizer.hasMoreTokens():
            raise Exception("Unexpected end of tokens in parameter list")

        token, ttype = self.tokenizer.peek()
        if token != ')':
            self._compile_type()
            self._eat(token_type=self.tokenizer.IDENTIFIER)

            while self.tokenizer.peek()[0] == ',':
                self._eat(',', self.tokenizer.SYMBOL)
                self._compile_type()
                self._eat(token_type=self.tokenizer.IDENTIFIER)

        self.indent_level -= 1
        self.write('</parameterList>')

    def compileSubroutineBody(self):
        """Compiles the body of a subroutine."""
        self.write('<subroutineBody>')
        self.indent_level += 1

        self._eat('{', self.tokenizer.SYMBOL)

        while self._is_next_token(['var']):
            self.compileVarDec()

        self.compileStatements()

        self._eat('}', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</subroutineBody>')

    def compileVarDec(self):
        """Compiles a var declaration."""
        self.write('<varDec>')
        self.indent_level += 1

        self._eat('var', self.tokenizer.KEYWORD)
        self._compile_type()
        self._compile_var_name_list()
        self._eat(';', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</varDec>')

    def compileLet(self):
        """Compiles a let statement."""
        self.write('<letStatement>')
        self.indent_level += 1

        self._eat('let', self.tokenizer.KEYWORD)
        self._eat(token_type=self.tokenizer.IDENTIFIER)

        if self.tokenizer.peek()[0] == '[':
            self._eat('[', self.tokenizer.SYMBOL)
            self.compileExpression()
            self._eat(']', self.tokenizer.SYMBOL)

        self._eat('=', self.tokenizer.SYMBOL)
        self.compileExpression()
        self._eat(';', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</letStatement>')

    def compileIf(self):
        """Compiles an if statement (with optional else)."""
        self.write('<ifStatement>')
        self.indent_level += 1

        self._eat('if', self.tokenizer.KEYWORD)
        self._eat('(', self.tokenizer.SYMBOL)
        self.compileExpression()
        self._eat(')', self.tokenizer.SYMBOL)
        self._eat('{', self.tokenizer.SYMBOL)
        self.compileStatements()
        self._eat('}', self.tokenizer.SYMBOL)

        if self.tokenizer.peek()[0] == 'else':
            self._eat('else', self.tokenizer.KEYWORD)
            self._eat('{', self.tokenizer.SYMBOL)
            self.compileStatements()
            self._eat('}', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</ifStatement>')

    def compileWhile(self):
        """Compiles a while statement."""
        self.write('<whileStatement>')
        self.indent_level += 1

        self._eat('while', self.tokenizer.KEYWORD)
        self._eat('(', self.tokenizer.SYMBOL)
        self.compileExpression()
        self._eat(')', self.tokenizer.SYMBOL)
        self._eat('{', self.tokenizer.SYMBOL)
        self.compileStatements()
        self._eat('}', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</whileStatement>')

    def compileDo(self):
        """Compiles a do statement."""
        self.write('<doStatement>')
        self.indent_level += 1

        self._eat('do', self.tokenizer.KEYWORD)
        self._compile_subroutine_call()
        self._eat(';', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</doStatement>')

    def compileReturn(self):
        """Compiles a return statement."""
        self.write('<returnStatement>')
        self.indent_level += 1

        self._eat('return', self.tokenizer.KEYWORD)
        if self.tokenizer.peek()[0] != ';':
            self.compileExpression()
        self._eat(';', self.tokenizer.SYMBOL)

        self.indent_level -= 1
        self.write('</returnStatement>')

    def compileStatements(self):
        """Compiles a series of statements."""
        self.write('<statements>')
        self.indent_level += 1

        statement_compilers = {
            'let': self.compileLet,
            'if': self.compileIf,
            'while': self.compileWhile,
            'do': self.compileDo,
            'return': self.compileReturn
        }

        while self.tokenizer.hasMoreTokens():
            token, ttype = self.tokenizer.peek()
            if (ttype != self.tokenizer.KEYWORD
                    or token not in statement_compilers):
                break
            statement_compilers[token]()

        self.indent_level -= 1
        self.write('</statements>')

    def compileExpression(self):
        """Compiles an expression."""
        self.write('<expression>')
        self.indent_level += 1

        self.compileTerm()

        ops = ['+', '-', '*', '/', '&', '|', '<', '>', '=']

        while self.tokenizer.peek()[0] in ops:
            self._eat(token_type=self.tokenizer.SYMBOL)
            self.compileTerm()

        self.indent_level -= 1
        self.write('</expression>')

    def compileTerm(self):
        """Compiles a term."""
        self.write('<term>')
        self.indent_level += 1

        token, ttype = self.tokenizer.peek()

        if ttype in (self.tokenizer.INT_CONST, self.tokenizer.STRING_CONST):
            self._eat(token_type=ttype)
        elif ttype == self.tokenizer.KEYWORD and token in [
            'true', 'false', 'null', 'this'
        ]:
            self._eat(token_type=self.tokenizer.KEYWORD)
        elif ttype == self.tokenizer.IDENTIFIER:
            self._eat(token_type=self.tokenizer.IDENTIFIER)
            self._handle_identifier_suffix()
        elif token == '(':
            self._eat('(', self.tokenizer.SYMBOL)
            self.compileExpression()
            self._eat(')', self.tokenizer.SYMBOL)
        elif token in ['-', '~']:
            self._eat(token_type=self.tokenizer.SYMBOL)
            self.compileTerm()
        else:
            raise Exception(
                f"Expected term, got {ttype} ('{token}')"
            )

        self.indent_level -= 1
        self.write('</term>')

    def _handle_identifier_suffix(self):
        token, ttype = self.tokenizer.peek()
        if token == '[':
            self._eat('[', self.tokenizer.SYMBOL)
            self.compileExpression()
            self._eat(']', self.tokenizer.SYMBOL)
        elif token in ['(', '.']:
            self._compile_subroutine_call(tail=True)

    def compileExpressionList(self):
        """Compiles a (possibly empty) list of expressions."""
        self.write('<expressionList>')
        self.indent_level += 1

        if self.tokenizer.peek()[0] != ')':
            self.compileExpression()
            while self.tokenizer.peek()[0] == ',':
                self._eat(',', self.tokenizer.SYMBOL)
                self.compileExpression()

        self.indent_level -= 1
        self.write('</expressionList>')

    def _compile_subroutine_call(self, tail=False):
        """Compiles a subroutine call, optionally after first identifier."""
        if not tail:
            self._eat(token_type=self.tokenizer.IDENTIFIER)
        if self.tokenizer.peek()[0] == '.':
            self._eat('.', self.tokenizer.SYMBOL)
            self._eat(token_type=self.tokenizer.IDENTIFIER)
        self._eat('(', self.tokenizer.SYMBOL)
        self.compileExpressionList()
        self._eat(')', self.tokenizer.SYMBOL)
