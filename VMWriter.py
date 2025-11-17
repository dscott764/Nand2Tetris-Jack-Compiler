class VMWriter:
    """Writes VM commands to an output file."""

    def __init__(self, output_file):
        """
        Initializes the VM writer.

        Args:
            output_file (str): Path to the output .vm file.
        """
        self.vm = open(output_file, 'w')

    def writePush(self, segment, index):
        """Writes a VM push command."""
        self.vm.write(f'push {segment} {index}\n')

    def writePop(self, segment, index):
        """Writes a VM pop command."""
        self.vm.write(f'pop {segment} {index}\n')

    def writeArithmetic(self, command):
        """Writes a VM arithmetic command (add, sub, neg, eq, gt, lt, and, or, not)."""
        self.vm.write(f'{command}\n')

    def writeLabel(self, label):
        """Writes a VM label command."""
        self.vm.write(f'label {label}\n')

    def writeGoto(self, label):
        """Writes a VM goto command."""
        self.vm.write(f'goto {label}\n')

    def writeIf(self, label):
        """Writes a VM if-goto command."""
        self.vm.write(f'if-goto {label}\n')

    def writeCall(self, name, nArgs):
        """Writes a VM call command."""
        self.vm.write(f'call {name} {nArgs}\n')

    def writeFunction(self, name, nLocals):
        """Writes a VM function command."""
        self.vm.write(f'function {name} {nLocals}\n')

    def writeReturn(self):
        """Writes a VM return command."""
        self.vm.write('return\n')

    def close(self):
        """Closes the output file."""
        self.vm.close()
