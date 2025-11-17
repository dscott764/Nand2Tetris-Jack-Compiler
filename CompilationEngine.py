# CompilationEngine.py
from SymbolTable import SymbolTable
from VMWriter import VMWriter
from JackTokenizer import JackTokenizer  # For testing, if needed

class CompilationEngine:
    """Compiles Jack code into VM code."""

    def __init__(self, tokenizer, output_file):
        """
        Initializes the compilation engine.

        Args:
            tokenizer (JackTokenizer): The tokenizer instance.
            output_file (str): Path to the output .vm file (we'll adjust extension).
        """
        self.tokenizer = tokenizer
        self.output_file = output_file.replace('.xml', '.vm') if output_file.endswith('.xml') else output_file + '.vm'
        self.vm_writer = VMWriter(self.output_file)
        self.symbol_table = SymbolTable()
        self.class_name = None
        self.label_count = 0

    def _eat(self, expected=None, token_type=None):
        """Consumes the next token, with optional checks."""
        if not self.tokenizer.hasMoreTokens():
            raise Exception("Unexpected end of tokens")
        self.tokenizer.advance()
        current = self.tokenizer.current_token
        ttype = self.tokenizer.tokenType()

        if expected and current != expected:
            raise Exception(f"Expected '{expected}', got '{current}'")
        if token_type and ttype != token_type:
            raise Exception(f"Expected token type {token_type}, got {ttype} ('{current}')")

    def _compile_type(self):
        """Compiles a type (keyword or identifier), returning the type string."""
        self.tokenizer.advance()
        ttype = self.tokenizer.tokenType()
        current = self.tokenizer.current_token
        if ttype == self.tokenizer.KEYWORD and current in ['int', 'char', 'boolean', 'void']:
            return current
        elif ttype == self.tokenizer.IDENTIFIER:
            return current
        else:
            raise Exception(f"Expected type (keyword or identifier), got {ttype} ('{current}')")

    def _compile_var_name_list(self, type_, kind):
        """Compiles a comma-separated list of varNames, starting with the first."""
        self._compile_var_name(type_, kind)
        while True:
            token, ttype = self.tokenizer.peek()
            if token != ',':
                break
            self._eat(',', self.tokenizer.SYMBOL)
            self._compile_var_name(type_, kind)

    def _compile_var_name(self, type_, kind):
        """Compiles a single variable name in a declaration, defining it in the symbol table."""
        self.tokenizer.advance()
        if self.tokenizer.tokenType() != self.tokenizer.IDENTIFIER:
            raise Exception(f"Expected identifier, got {self.tokenizer.tokenType()} ('{self.tokenizer.current_token}')")
        name = self.tokenizer.current_token
        self.symbol_table.define(name, type_, kind)

    def _segment_from_kind(self, kind):
        mapping = {
            'STATIC': 'static',
            'FIELD': 'this',
            'ARG': 'argument',
            'VAR': 'local'
        }
        return mapping.get(kind)

    def _push_var(self, name):
        kind = self.symbol_table.kindOf(name)
        if kind is None:
            raise Exception(f"Undefined variable: {name}")
        segment = self._segment_from_kind(kind)
        index = self.symbol_table.indexOf(name)
        self.vm_writer.writePush(segment, index)

    def _is_next_token(self, tokens):
        token, ttype = self.tokenizer.peek()
        return ttype == self.tokenizer.KEYWORD and token in tokens

    def _new_label(self, prefix):
        self.label_count += 1
        return prefix + str(self.label_count)

    def compileClass(self):
        """Compiles a complete class."""
        self._eat('class', self.tokenizer.KEYWORD)
        self.tokenizer.advance()

        if self.tokenizer.tokenType() != self.tokenizer.IDENTIFIER:
            raise Exception(f"Expected class name (identifier), got {self.tokenizer.tokenType()} ('{self.tokenizer.current_token}')")

        self.class_name = self.tokenizer.current_token  # Store for later use
        self._eat('{', self.tokenizer.SYMBOL)

        while self._is_next_token(['static', 'field']):
            self.compileClassVarDec()

        while self._is_next_token(['constructor', 'function', 'method']):
            self.compileSubroutine()

        self._eat('}', self.tokenizer.SYMBOL)
        self.vm_writer.close()

    def compileClassVarDec(self):
        """Compiles a static or field declaration."""
        self.tokenizer.advance()
        kind_str = self.tokenizer.current_token
        if self.tokenizer.tokenType() != self.tokenizer.KEYWORD or kind_str not in ['static', 'field']:
            raise Exception(f"Expected 'static' or 'field' keyword, got {self.tokenizer.tokenType()} ('{kind_str}')")
        kind = kind_str.upper()  # 'STATIC' or 'FIELD'
        type_ = self._compile_type()
        self._compile_var_name_list(type_, kind)
        self._eat(';', self.tokenizer.SYMBOL)

    def compileSubroutine(self):
        """Compiles a subroutine (constructor, function, or method)."""
        self.tokenizer.advance()
        sub_kind = self.tokenizer.current_token
        if self.tokenizer.tokenType() != self.tokenizer.KEYWORD or sub_kind not in ['constructor', 'function', 'method']:
            raise Exception(f"Expected 'constructor', 'function', or 'method' keyword, got {self.tokenizer.tokenType()} ('{sub_kind}')")
        self.symbol_table.startSubroutine()
        return_type = self._compile_type()
        self.return_type = return_type 
        self.tokenizer.advance()
        if self.tokenizer.tokenType() != self.tokenizer.IDENTIFIER:
            raise Exception(f"Expected subroutine name (identifier), got {self.tokenizer.tokenType()} ('{self.tokenizer.current_token}')")
        name = self.tokenizer.current_token
        if sub_kind == 'method':
            self.symbol_table.define('this', self.class_name, 'ARG')
        self._eat('(', self.tokenizer.SYMBOL)
        self.compileParameterList()
        self._eat(')', self.tokenizer.SYMBOL)
        self.compileSubroutineBody(sub_kind, return_type, name)

    def compileParameterList(self):
        """Compiles a (possibly empty) parameter list."""
        token, ttype = self.tokenizer.peek()
        if token != ')':
            type_ = self._compile_type()
            self._compile_var_name(type_, 'ARG')
            while self.tokenizer.peek()[0] == ',':
                self._eat(',', self.tokenizer.SYMBOL)
                type_ = self._compile_type()
                self._compile_var_name(type_, 'ARG')

    def compileSubroutineBody(self, sub_kind, return_type, sub_name):
        """Compiles the body of a subroutine."""
        self._eat('{', self.tokenizer.SYMBOL)

        while self._is_next_token(['var']):
            self.compileVarDec()

        n_locals = self.symbol_table.varCount('VAR')
        self.vm_writer.writeFunction(self.class_name + '.' + sub_name, n_locals)

        if sub_kind == 'constructor':
            n_fields = self.symbol_table.varCount('FIELD')
            self.vm_writer.writePush('constant', n_fields)
            self.vm_writer.writeCall('Memory.alloc', 1)
            self.vm_writer.writePop('pointer', 0)

        if sub_kind == 'method':
            self.vm_writer.writePush('argument', 0)
            self.vm_writer.writePop('pointer', 0)

        self.compileStatements()
        self._eat('}', self.tokenizer.SYMBOL)

    def compileVarDec(self):
        """Compiles a var declaration."""
        self._eat('var', self.tokenizer.KEYWORD)
        type_ = self._compile_type()
        self._compile_var_name_list(type_, 'VAR')
        self._eat(';', self.tokenizer.SYMBOL)

    def compileStatements(self):
        """Compiles a series of statements."""
        while self._is_next_token(['let', 'if', 'while', 'do', 'return']):
            token = self.tokenizer.peek()[0]
            if token == 'let':
                self.compileLet()
            elif token == 'if':
                self.compileIf()
            elif token == 'while':
                self.compileWhile()
            elif token == 'do':
                self.compileDo()
            elif token == 'return':
                self.compileReturn()

    def compileLet(self):
        """Compiles a let statement."""
        self._eat('let', self.tokenizer.KEYWORD)
        self.tokenizer.advance()
        if self.tokenizer.tokenType() != self.tokenizer.IDENTIFIER:
            raise Exception(f"Expected variable name (identifier), got {self.tokenizer.tokenType()} ('{self.tokenizer.current_token}')")
        name = self.tokenizer.current_token
        is_array = self.tokenizer.peek()[0] == '['
        if is_array:
            self._push_var(name)
            self._eat('[', self.tokenizer.SYMBOL)
            self.compileExpression()
            self._eat(']', self.tokenizer.SYMBOL)
            self.vm_writer.writeArithmetic('add')
        self._eat('=', self.tokenizer.SYMBOL)
        self.compileExpression()
        self._eat(';', self.tokenizer.SYMBOL)
        if is_array:
            self.vm_writer.writePop('temp', 0)  # Temp save the expr value
            self.vm_writer.writePop('pointer', 1)  # Set that to the computed address
            self.vm_writer.writePush('temp', 0)
            self.vm_writer.writePop('that', 0)  # Pop expr value to array element
        else:
            kind = self.symbol_table.kindOf(name)
            if kind is None:
                raise Exception(f"Undefined variable: {name}")
            segment = self._segment_from_kind(kind)
            index = self.symbol_table.indexOf(name)
            self.vm_writer.writePop(segment, index)

    def compileIf(self):
        """Compiles an if statement (with optional else)."""
        self._eat('if', self.tokenizer.KEYWORD)
        self._eat('(', self.tokenizer.SYMBOL)
        self.compileExpression()
        self._eat(')', self.tokenizer.SYMBOL)
        self.vm_writer.writeArithmetic('not')
        else_label = self._new_label('IF_ELSE_')
        end_label = self._new_label('IF_END_')
        self.vm_writer.writeIf(else_label)
        self._eat('{', self.tokenizer.SYMBOL)
        self.compileStatements()
        self._eat('}', self.tokenizer.SYMBOL)
        self.vm_writer.writeGoto(end_label)
        self.vm_writer.writeLabel(else_label)
        if self.tokenizer.peek()[0] == 'else':
            self._eat('else', self.tokenizer.KEYWORD)
            self._eat('{', self.tokenizer.SYMBOL)
            self.compileStatements()
            self._eat('}', self.tokenizer.SYMBOL)
        self.vm_writer.writeLabel(end_label)

    def compileWhile(self):
        """Compiles a while statement."""
        self._eat('while', self.tokenizer.KEYWORD)
        start_label = self._new_label('WHILE_START_')
        end_label = self._new_label('WHILE_END_')
        self.vm_writer.writeLabel(start_label)
        self._eat('(', self.tokenizer.SYMBOL)
        self.compileExpression()
        self._eat(')', self.tokenizer.SYMBOL)
        self.vm_writer.writeArithmetic('not')
        self.vm_writer.writeIf(end_label)
        self._eat('{', self.tokenizer.SYMBOL)
        self.compileStatements()
        self._eat('}', self.tokenizer.SYMBOL)
        self.vm_writer.writeGoto(start_label)
        self.vm_writer.writeLabel(end_label)

    def compileDo(self):
        """Compiles a do statement."""
        self._eat('do', self.tokenizer.KEYWORD)
        self._compile_subroutine_call()
        self._eat(';', self.tokenizer.SYMBOL)
        self.vm_writer.writePop('temp', 0)  # Discard return value

    def compileReturn(self):
        """Compiles a return statement."""
        self._eat('return', self.tokenizer.KEYWORD)
        has_expr = self.tokenizer.peek()[0] != ';'
        if has_expr:
            self.compileExpression()  # Parses but no VM code yet
        if not has_expr:
            if self.return_type == 'void':
                self.vm_writer.writePush('constant', 0)
            else:
                self.vm_writer.writePush('pointer', 0)  # For constructors without explicit return
        self._eat(';', self.tokenizer.SYMBOL)
        self.vm_writer.writeReturn()

    def compileExpression(self):
        """Compiles an expression."""
        self.compileTerm()
        ops = {
            '+': 'add',
            '-': 'sub',
            '*': 'call Math.multiply 2',
            '/': 'call Math.divide 2',
            '&': 'and',
            '|': 'or',
            '<': 'lt',
            '>': 'gt',
            '=': 'eq'
        }
        while self.tokenizer.peek()[0] in ops:
            op = self.tokenizer.peek()[0]
            self._eat(token_type=self.tokenizer.SYMBOL)
            self.compileTerm()
            if op in ['*', '/']:
                self.vm_writer.writeCall(ops[op].split()[1], 2)
            else:
                self.vm_writer.writeArithmetic(ops[op])

    def compileTerm(self):
        """Compiles a term."""
        token, ttype = self.tokenizer.peek()
        if ttype == self.tokenizer.INT_CONST:
            self.tokenizer.advance()
            self.vm_writer.writePush('constant', int(self.tokenizer.current_token))
        elif ttype == self.tokenizer.STRING_CONST:
            self.tokenizer.advance()
            s = self.tokenizer.current_token
            self.vm_writer.writePush('constant', len(s))
            self.vm_writer.writeCall('String.new', 1)
            for char in s:
                self.vm_writer.writePush('constant', ord(char))
                self.vm_writer.writeCall('String.appendChar', 2)
        elif ttype == self.tokenizer.KEYWORD and token in ['true', 'false', 'null', 'this']:
            self.tokenizer.advance()
            if token == 'true':
                self.vm_writer.writePush('constant', 0)
                self.vm_writer.writeArithmetic('not')
            elif token in ['false', 'null']:
                self.vm_writer.writePush('constant', 0)
            elif token == 'this':
                self.vm_writer.writePush('pointer', 0)
        elif ttype == self.tokenizer.IDENTIFIER:
            self.tokenizer.advance()
            name = self.tokenizer.current_token
            next_token = self.tokenizer.peek()[0]
            if next_token == '[':
                # Array access: push a[b]
                self._push_var(name)
                self._eat('[', self.tokenizer.SYMBOL)
                self.compileExpression()  # Compile b (pushes the index)
                self._eat(']', self.tokenizer.SYMBOL)
                self.vm_writer.writeArithmetic('add')  # Add index to base address
                self.vm_writer.writePop('pointer', 1)  # Set 'that' to the address
                self.vm_writer.writePush('that', 0)  # Push the value at that address
            elif next_token in ['(', '.']:
                self._compile_subroutine_call(tail=True)
            else:
                # Simple variable: push it
                self._push_var(name)
        elif token == '(':
            self._eat('(', self.tokenizer.SYMBOL)
            self.compileExpression()
            self._eat(')', self.tokenizer.SYMBOL)
        elif token in ['-', '~']:
            self._eat(token_type=self.tokenizer.SYMBOL)
            self.compileTerm()
            if token == '-':
                self.vm_writer.writeArithmetic('neg')
            else:
                self.vm_writer.writeArithmetic('not')
        else:
            raise Exception(f"Expected term, got {ttype} ('{token}')")

    def compileExpressionList(self):
        """Compiles a (possibly empty) list of expressions."""
        n_args = 0
        if self.tokenizer.peek()[0] != ')':
            self.compileExpression()
            n_args += 1
            while self.tokenizer.peek()[0] == ',':
                self._eat(',', self.tokenizer.SYMBOL)
                self.compileExpression()
                n_args += 1
        return n_args

    def _compile_subroutine_call(self, tail=False):
        """Compiles a subroutine call, optionally after first identifier."""
        if not tail:
            self.tokenizer.advance()
            if self.tokenizer.tokenType() != self.tokenizer.IDENTIFIER:
                raise Exception(f"Expected identifier for subroutine call, got {self.tokenizer.tokenType()} ('{self.tokenizer.current_token}')")
            first_name = self.tokenizer.current_token
        else:
            first_name = self.tokenizer.current_token  # Already advanced in caller (e.g., term)
        dot = self.tokenizer.peek()[0] == '.'

        n_args = 0
        full_name = ''
        if dot:
            kind = self.symbol_table.kindOf(first_name)
            if kind is not None:
                # Method call on object variable
                self._push_var(first_name)
                full_name = self.symbol_table.typeOf(first_name) + '.'
                n_args = 1
            else:
                # Function or constructor call on class
                full_name = first_name + '.'
            self._eat('.', self.tokenizer.SYMBOL)
            self.tokenizer.advance()
            if self.tokenizer.tokenType() != self.tokenizer.IDENTIFIER:
                raise Exception(f"Expected subroutine name (identifier), got {self.tokenizer.tokenType()} ('{self.tokenizer.current_token}')")
            sub_name = self.tokenizer.current_token
            full_name += sub_name
        else:
            # Local method call
            self.vm_writer.writePush('pointer', 0)
            full_name = self.class_name + '.' + first_name
            n_args = 1
        self._eat('(', self.tokenizer.SYMBOL)
        n_args += self.compileExpressionList()
        self._eat(')', self.tokenizer.SYMBOL)
        self.vm_writer.writeCall(full_name, n_args)
