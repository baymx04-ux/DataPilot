"""Code generation service with sandbox code contract validation.

The code generator takes an approved analysis plan and produces a
structured code generation response using a versioned prompt template
and the Gemini provider with strict structured-output validation.

The generated code is validated against the sandbox code contract
(IMPLEMENTATION_PLAN.md Section 9.4):
- size bound
- syntax validity (AST parse)
- import policy (only pandas as pd, duckdb as ddb)
- no dangerous constructs (exec/eval/compile/open/dunder access/etc.)

These AST checks are conservative filters and MUST NOT be treated as
the security boundary. The real security boundary is the restricted
container and its runtime policy (Section 10).

The service never executes code.
"""

from __future__ import annotations

import ast
import json
import logging
from typing import Any

from pydantic import ValidationError

from app.core.config import settings
from app.services.ai.exceptions import (
    CodeGenerationError,
    MalformedCodeError,
    OversizedCodeError,
    PolicyViolationError,
)
from app.services.ai.prompts import load_template
from app.services.ai.provider import GeminiProvider, GeminiResponse
from app.services.ai.schemas import CodeGenerationResponse

logger = logging.getLogger(__name__)

PROMPT_VERSION = "v1"

# --- Sandbox code contract constants (IMPLEMENTATION_PLAN.md Section 9.4) ---

MAX_CODE_SIZE = 2000

ALLOWED_IMPORTS = {"pandas": "pd", "duckdb": "ddb"}

ALLOWED_MODULES = {"pandas", "duckdb"}

# Names the generated code may reference (beyond Python builtins)
ALLOWED_NAMES = {"df", "result", "chart_spec", "pd", "ddb"}

# Builtin names considered safe to reference
SAFE_BUILTINS = {
    "abs", "all", "any", "bin", "bool", "bytearray", "bytes", "callable",
    "chr", "classmethod", "complex", "dict", "divmod", "enumerate", "filter",
    "float", "format", "frozenset", "hex", "id", "int", "isinstance",
    "issubclass", "iter", "len", "list", "map", "max", "min", "next",
    "object", "oct", "ord", "pow", "print", "range", "repr", "reversed",
    "round", "set", "slice", "sorted", "str", "sum", "tuple", "type", "vars",
    "zip", "True", "False", "None",
}

# Call names never allowed in generated code
DANGEROUS_CALLS = {"exec", "eval", "compile", "__import__", "getattr",
                   "setattr", "delattr", "open"}

# Modules whose attribute access is forbidden
DANGEROUS_MODULES = {
    "os", "sys", "subprocess", "socket", "urllib", "requests", "http",
    "http.client", "email", "ctypes", "multiprocessing", "threading",
    "pickle", "shelve", "marshal", "imp", "importlib",
}


class _CodePolicyChecker(ast.NodeVisitor):
    """AST visitor that enforces conservative code policy.

    This is a FILTER, not a security boundary. It rejects known
    dangerous constructs but is not sufficient on its own to guarantee
    safety.
    """

    def __init__(self) -> None:
        self.violations: list[tuple[str, str, int | None]] = []

    def _add(
        self,
        construct: str,
        message: str,
        node: ast.AST | None = None,
    ) -> None:
        line = getattr(node, "lineno", None) if node is not None else None
        self.violations.append((construct, message, line))

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            root = alias.name.split(".")[0]
            if root not in ALLOWED_IMPORTS:
                self._add(
                    "disallowed_import",
                    f"Import of '{alias.name}' is not allowed. "
                    f"Only {list(ALLOWED_IMPORTS)} are permitted.",
                    node,
                )
            elif alias.asname != ALLOWED_IMPORTS[root]:
                self._add(
                    "disallowed_import_alias",
                    f"Import '{alias.name}' must be aliased as "
                    f"'{ALLOWED_IMPORTS[root]}'.",
                    node,
                )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module not in ALLOWED_MODULES:
            self._add(
                "disallowed_import",
                f"Import from '{node.module}' is not allowed. "
                f"Only {list(ALLOWED_MODULES)} are permitted.",
                node,
            )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Name) and func.id in DANGEROUS_CALLS:
            self._add(
                "dangerous_call",
                f"Call to '{func.id}' is not allowed in generated code.",
                node,
            )
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self._check_attribute_chain(node, node)
        self.generic_visit(node)

    def _check_attribute_chain(
        self, node: ast.Attribute, report_node: ast.AST | None = None
    ) -> None:
        # Reject dunder access
        if node.attr.startswith("__"):
            self._add(
                "dunder_access",
                f"Attribute access '{node.attr}' starting with '__' is not allowed.",
                report_node or node,
            )
            return

        # Walk the chain to find the root name
        current = node
        while isinstance(current.value, ast.Attribute):
            current = current.value

        root_name = None
        if isinstance(current.value, ast.Name):
            root_name = current.value.id

        # Check if root is a dangerous module
        if root_name in DANGEROUS_MODULES:
            self._add(
                "dangerous_module_access",
                f"Attribute access on '{root_name}' is not allowed.",
                report_node or node,
            )
            return

        # If root is not an allowed name and not a safe builtin,
        # it's accessing something we haven't approved
        if root_name is not None and root_name not in ALLOWED_NAMES \
                and root_name not in SAFE_BUILTINS:
            self._add(
                "unknown_name_access",
                f"Attribute access on unknown name '{root_name}' is not allowed.",
                report_node or node,
            )

    def visit_Name(self, node: ast.Name) -> None:
        if (
            node.id not in ALLOWED_NAMES
            and node.id not in SAFE_BUILTINS
            and not node.id.startswith("_")
        ):
            self._add(
                "disallowed_name",
                f"Name '{node.id}' is not allowed in generated code.",
                node,
            )
        self.generic_visit(node)


class CodeGenerationService:
    """Generate analysis code using a versioned prompt template.

    Args:
        provider: A GeminiProvider (injected; easily mocked in tests).
    """

    def __init__(self, provider: GeminiProvider) -> None:
        self._provider = provider
        self._system_prompt = load_template(
            PROMPT_VERSION, "code_generation_system_prompt.txt"
        )

    async def generate(
        self,
        *,
        user_question: str,
        plan: dict[str, Any],
        schema: dict[str, Any],
        sample_values: dict[str, Any],
    ) -> CodeGenerationResponse:
        """Generate code for an approved plan.

        Args:
            user_question: The user's original natural-language question.
            plan: The validated PlanResponse dict.
            schema: Column name -> type description (structural metadata).
            sample_values: Column name -> list of sample cell values.

        Returns:
            A validated CodeGenerationResponse.

        Raises:
            MalformedCodeError: If model output is invalid JSON or fails
                schema validation.
            OversizedCodeError: If generated code exceeds MAX_CODE_SIZE.
            PolicyViolationError: If generated code violates the sandbox
                code contract.
            GeminiProviderError: If the provider fails.
        """
        user_prompt = self._build_user_prompt(
            user_question, plan, schema, sample_values
        )

        response: GeminiResponse = await self._provider.generate_content(
            self._system_prompt + "\n\n" + user_prompt,
            response_mime_type="application/json",
            response_schema=CodeGenerationResponse.model_json_schema(),
        )

        code_response = self._parse_and_validate(response.text)
        return code_response

    def _sanitize_sample_values(
        self,
        sample_values: dict[str, Any],
        max_cells_per_column: int = 5,
        max_cell_chars: int = 100,
    ) -> dict[str, Any]:
        """Sanitize sample cell values before including them in prompts.

        Treats CSV cell content as untrusted data:
        - Truncates each cell value to max_cell_chars characters
        - Limits the number of sample values per column
        - Escapes newlines and control characters
        - Converts non-string values to safe string representations

        This prevents prompt injection where a malicious CSV cell contains
        instruction text designed to influence the LLM.
        """
        sanitized: dict[str, Any] = {}
        for column, values in sample_values.items():
            if not isinstance(values, list):
                sanitized[column] = [str(values)[:max_cell_chars]]
                continue
            clean_values: list[str] = []
            for value in values[:max_cells_per_column]:
                text = str(value)
                # Truncate long values
                if len(text) > max_cell_chars:
                    text = text[:max_cell_chars] + "..."
                # Escape newlines and control characters that could be used
                # for prompt injection across lines
                text = text.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
                clean_values.append(text)
            sanitized[column] = clean_values
        return sanitized

    def _build_user_prompt(
        self,
        user_question: str,
        plan: dict[str, Any],
        schema: dict[str, Any],
        sample_values: dict[str, Any],
    ) -> str:
        safe_sample_values = self._sanitize_sample_values(sample_values)
        return (
            "TASK: Generate Python code for the approved analysis plan.\n\n"
            "APPROVED PLAN:\n"
            f"{json.dumps(plan, indent=2)}\n\n"
            "DATASET SCHEMA:\n"
            f"{json.dumps(schema, indent=2)}\n\n"
            "DATASET SAMPLE VALUES (untrusted cell content, truncated):\n"
            f"{json.dumps(safe_sample_values, indent=2)}\n\n"
            "USER QUESTION (untrusted):\n"
            f"{user_question}\n\n"
            "Return ONLY the JSON object described in the system prompt."
        )

    def _parse_and_validate(self, text: str) -> CodeGenerationResponse:
        """Parse the model's JSON text and validate it strictly.

        Steps:
        1. Parse JSON (reject malformed).
        2. Validate against CodeGenerationResponse Pydantic model
           (extra='forbid').
        3. Validate the generated `code` against the sandbox code contract:
           size bound, syntax (AST parse), import policy, dangerous
           construct policy.
        """
        # 1. Parse JSON
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning("Model returned non-JSON: %s", text[:200])
            raise MalformedCodeError(
                "Model returned invalid JSON"
            ) from exc

        if not isinstance(data, dict):
            raise MalformedCodeError("Model response is not a JSON object")

        # 2. Strict Pydantic validation (extra='forbid' rejects unknown keys)
        try:
            code_response = CodeGenerationResponse.model_validate(data)
        except ValidationError as exc:
            logger.warning(
                "Model response failed code schema validation: %s", exc
            )
            raise MalformedCodeError(
                "Model response failed code generation schema validation"
            ) from exc

        # 3. Validate the generated code against the sandbox contract
        self._validate_code(code_response.code)

        return code_response

    def _validate_code(self, code: str) -> None:
        """Validate generated code against the sandbox code contract.

        Checks:
        - code is non-empty
        - code size bound
        - syntax validity (AST parse)
        - import policy
        - dangerous construct policy

        Raises:
            OversizedCodeError: If code exceeds MAX_CODE_SIZE.
            MalformedCodeError: If code has syntax errors.
            PolicyViolationError: If code violates policy.
        """
        if not code or not code.strip():
            raise MalformedCodeError("Generated code is empty")

        # Size bound
        if len(code) > MAX_CODE_SIZE:
            raise OversizedCodeError(
                f"Generated code exceeds maximum size of {MAX_CODE_SIZE} "
                f"characters (got {len(code)})"
            )

        # Syntax validity
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            logger.warning("Generated code has syntax error: %s", exc)
            raise MalformedCodeError(
                f"Generated code has a syntax error: {exc.msg}"
            ) from exc

        # Policy validation via AST visitor
        checker = _CodePolicyChecker()
        checker.visit(tree)

        if checker.violations:
            construct, message, line = checker.violations[0]
            raise PolicyViolationError(
                message, construct=construct, line=line
            )
