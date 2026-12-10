"""Exceptions thrown by the bytecode compiler."""

from typing import Any, Optional


class CompilerError(RuntimeError):
    """Base class for all errors thrown by the bytecode compiler."""

    pass


class UnsupportedInputFormatError(RuntimeError):
    """Exception thrown when the input file format is not supported by the
    compiler."""

    def __init__(
        self,
        message: Optional[str] = None,
        *,
        format: Optional[str] = None,
        filename: Optional[str] = None,
    ):
        self.format = format
        self.filename = filename

        if message is None:
            if format is not None:
                message = f"Unsupported file format: {format}"
            elif filename is not None:
                message = f"Unsupported file format: {filename}"
            else:
                message = "Unsupported file format"

        super().__init__(message)


class InvalidColorError(RuntimeError):
    """Exception thrown when the input file contains an invalid or unknown
    color specification."""

    def __init__(self, color: Any, message: Optional[str] = None):
        self.color = color
        message = message or f"Invalid color in input: {color!r}"
        super().__init__(message)


class InvalidDurationError(RuntimeError):
    """Exception thrown when the input file contains an invalid duration."""

    def __init__(self, duration: Any, message: Optional[str] = None):
        self.duration = duration
        message = message or f"Invalid duration in input: {duration!r}"
        super().__init__(message)


class DuplicateLabelError(RuntimeError):
    """Exception thrown when the input file contains a duplicate label."""

    def __init__(self, label, message=None):
        self.label = label
        message = message or f"Duplicate label in input: {label!r}"
        super().__init__(message)


class MarkerNotResolvableError(CompilerError):
    """Exception thrown by a marker when the marker cannot be replaced with "real"
    bytecode in the bytecode stream, most likely because the marker does not "know"
    all the information it needs to replace itself with bytecode."""

    def __init__(self, marker, message=None):
        self.marker = marker
        message = message or f"Marker not resolvable; {marker!r}"
        super().__init__(message)


class InvalidASTFormatError(RuntimeError):
    """Exception thrown when the compiler tries to parse an AST file with an
    invalid or unsupported format."""

    def __init__(self, filename, format, message=None):
        self.filename = filename
        self.format = format
        message = message or self._get_default_message()
        super().__init__(message)

    def _get_default_message(self):
        if self.format is None:
            return f"The AST file {self.filename!r} has an unknown format"
        else:
            return (
                "The AST file {0.filename!r} has an unknown format: "
                "{0.format!r}".format(self)
            )


class BytecodeParserError(RuntimeError):
    """Exception thrown for all sorts of parsing errors when reading bytecode
    representation of an AST from a stream.
    """

    pass


class BytecodeParserEOFError(BytecodeParserError):
    """Exception thrown when trying to read some bytecode object from a stream
    and the end of the stream has been reached.
    """

    def __init__(self, cls, message: Optional[str] = None):
        """Constructor.

        Parameters:
            cls (callable): the AST node class that we have tried to read
        """
        self.cls = cls
        message = message or self._get_default_message()
        super().__init__(message)

    def _get_default_message(self) -> str:
        if self.cls is None:
            return "EOF reached while parsing bytecode"
        else:
            return "EOF reached while parsing {} from bytecode".format(
                getattr(self.cls, "__name__", "unknown class instance")
            )
