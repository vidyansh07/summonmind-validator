# Architecture Documentation

## Overview

The SummonMind Validator is a lightweight JSON validation service built with FastAPI. It provides dynamic schema validation, computed field resolution, and rule-based evaluation in a single, maintainable Python file.

## Design Principles

1. **Minimal & Clean**: Single-file application (`main.py`) with clear separation of concerns
2. **Readability First**: Well-documented functions with type hints
3. **Safe Defaults**: Depth guards to prevent infinite recursion
4. **Explicit Error Handling**: Clear, actionable error messages

## Core Components

### 1. Type Validation (`validate_type`)

**Purpose**: Validates that field values match their declared types in the schema.

**Supported Types**:
- `string` → Python `str`
- `number` → Python `int` or `float`
- `boolean` → Python `bool`

**Implementation**:
```python
type_mapping = {
    'string': str,
    'number': (int, float),
    'boolean': bool
}
```

**Logic**:
1. Map schema type strings to Python types
2. Use `isinstance()` to check value against expected type
3. Return boolean result

**Example**:
```python
validate_type("John", "string")  # True
validate_type(25, "number")      # True
validate_type("25", "number")    # False
```

### 2. Computed Field Resolution (`resolve_computed_fields`)

**Purpose**: Resolves template strings that reference other fields in the data.

**Template Syntax**: `{{fieldName}}`

**Depth Guard**: Critical safety feature to prevent infinite recursion.

**Implementation Details**:

1. **Pattern Matching**:
   - Uses regex: `r'\{\{(\w+)\}\}'`
   - Finds all `{{fieldName}}` patterns in string values

2. **Recursive Resolution**:
   - If a referenced field also contains templates, recursively resolve it
   - Track depth at each recursion level

3. **Depth Guard**:
   ```python
   if depth >= MAX_DEPTH:
       return {}, "Max evaluation depth reached"
   ```
   - `MAX_DEPTH = 5` (configurable constant)
   - Returns error if exceeded
   - Prevents infinite loops and stack overflow

4. **Resolution Process**:
   ```
   Step 1: Identify all {{placeholder}} patterns
   Step 2: For each placeholder:
           a. Check if referenced field exists
           b. Get referenced field value
           c. If value contains templates, recurse (depth + 1)
           d. Replace placeholder with resolved value
   Step 3: Return resolved data
   ```

**Example Scenarios**:

**Simple Resolution**:
```json
{
  "firstName": "John",
  "lastName": "Doe",
  "fullName": "{{firstName}} {{lastName}}"
}
// Resolves to: "fullName": "John Doe"
```

**Nested Resolution** (Depth = 2):
```json
{
  "first": "John",
  "last": "Doe",
  "name": "{{first}} {{last}}",
  "greeting": "Hello, {{name}}!"
}
// Resolves to: "greeting": "Hello, John Doe!"
```

**Depth Exceeded** (> 5 levels):
```json
{
  "a": "{{b}}",
  "b": "{{c}}",
  "c": "{{d}}",
  "d": "{{e}}",
  "e": "{{f}}",
  "f": "{{a}}"  // Circular reference
}
// Returns: {"error": "Max evaluation depth reached"}
```

### 3. Rule Evaluation (`evaluate_rules`)

**Purpose**: Executes declarative conditions against validated data.

**Rule Structure**:
```json
{
  "field": "age",
  "condition": "value >= 18",
  "message": "Must be 18 or older"
}
```

**Implementation**:

1. **Evaluation Context**:
   ```python
   eval_globals = {
       "__builtins__": {},  # Disable built-in functions
       "value": field_value  # Only expose current field value
   }
   ```

2. **Safety Considerations**:
   - Restricted `eval()` with minimal globals
   - No access to `__builtins__` (prevents malicious code)
   - Only `value` variable available in condition
   - **Note**: For production, use `simpleeval` library

3. **Evaluation Process**:
   ```
   For each rule:
     1. Check if referenced field exists
     2. Extract field value
     3. Create restricted evaluation context
     4. Evaluate condition expression
     5. If False, add error message to results
   ```

**Supported Operations**:
- Comparisons: `>`, `<`, `>=`, `<=`, `==`, `!=`
- Boolean: `and`, `or`, `not`
- Arithmetic: `+`, `-`, `*`, `/`, `%`
- Membership: `in`, `not in`

**Example Rules**:
```python
# Age validation
{"field": "age", "condition": "value >= 18", "message": "Must be adult"}

# Range validation
{"field": "score", "condition": "value >= 0 and value <= 100", "message": "Invalid score"}

# String validation
{"field": "email", "condition": "'@' in value", "message": "Invalid email"}
```

**Security Note**:
The use of `eval()` is documented as acceptable for this 45-minute screening assignment. In production:
- Use `simpleeval` library for safe expression evaluation
- Or implement a custom AST-based parser
- Or use a rule engine like `durable_rules`

## Request Flow

```
1. HTTP POST /validate
   ↓
2. Parse JSON request body
   ↓
3. Type Validation
   - Check each field against schema
   - Collect type mismatch errors
   ↓
4. [If errors] Return 400 with {"errors": [...]}
   ↓
5. Computed Field Resolution
   - Resolve all {{template}} strings
   - Enforce MAX_DEPTH = 5
   ↓
6. [If depth exceeded] Return 400 with {"error": "..."}
   ↓
7. Rule Evaluation
   - Execute each rule condition
   - Collect rule violation errors
   ↓
8. [If rule errors] Return 400 with {"errors": [...]}
   ↓
9. Return 200 with {"validatedData": {...}}
```

## Error Handling Strategy

### Error Types

1. **Type Validation Errors**:
   ```json
   {"errors": ["Field 'age' should be of type 'number'"]}
   ```

2. **Missing Field Errors**:
   ```json
   {"errors": ["Missing required field 'firstName'"]}
   ```

3. **Depth Exceeded Error**:
   ```json
   {"error": "Max evaluation depth reached"}
   ```

4. **Rule Violation Errors**:
   ```json
   {"errors": ["Must be 18 or older"]}
   ```

5. **Rule Evaluation Errors**:
   ```json
   {"errors": ["Rule evaluation error for field 'age': invalid syntax"]}
   ```

### HTTP Status Codes

- **200 OK**: Validation successful, returns `{"validatedData": {...}}`
- **400 Bad Request**: Validation failed, returns error details
- **422 Unprocessable Entity**: Invalid request structure (handled by FastAPI/Pydantic)

## Data Models

### ValidationRequest (Pydantic)
```python
{
  "schema": Dict[str, Any],      # Field → Type mapping
  "data": Dict[str, Any],        # Data to validate
  "rules": Optional[List[Dict]]  # Rule definitions
}
```

### ValidationResponse (Success)
```python
{
  "validatedData": Dict[str, Any]  # Validated and resolved data
}
```

### ErrorResponse (Failure)
```python
{
  "errors": List[str]  # Error messages
}
# OR
{
  "error": str  # Single critical error
}
```

## Configuration

### Constants
- `MAX_DEPTH = 5`: Maximum recursion depth for computed fields
- `Host = 0.0.0.0`: Listen on all network interfaces
- `Port = 8000`: Default HTTP port

### Extensibility Points

1. **Add New Types**: Extend `type_mapping` in `validate_type()`
2. **Custom Validators**: Add validation functions called from main endpoint
3. **Rule Extensions**: Add custom operators in `eval_globals`
4. **Middleware**: Add FastAPI middleware for logging, auth, etc.

## Performance Considerations

1. **O(n) Type Validation**: Linear in number of schema fields
2. **O(n × d) Computed Fields**: Where `n` = fields, `d` = depth (max 5)
3. **O(r) Rule Evaluation**: Linear in number of rules
4. **Memory**: Minimal - single data copy for resolution

## Testing Strategy

1. **Unit Tests** (Recommended for production):
   - Test `validate_type()` with all type combinations
   - Test `resolve_computed_fields()` with various depths
   - Test `evaluate_rules()` with different conditions

2. **Integration Tests** (`test_assignment.py`):
   - Valid payload → 200 response
   - Invalid payload → 400 response with errors

3. **Edge Cases to Consider**:
   - Circular references in computed fields
   - Non-existent field references
   - Malicious rule conditions
   - Empty schema/data
   - Very deep nesting (depth > 5)

## Production Readiness Checklist

For converting this screening assignment to production:

- [ ] Replace `eval()` with `simpleeval` library
- [ ] Add comprehensive unit tests (pytest)
- [ ] Add request rate limiting
- [ ] Add authentication/authorization
- [ ] Add structured logging (JSON logs)
- [ ] Add monitoring/metrics (Prometheus)
- [ ] Add input sanitization
- [ ] Add schema caching for repeated validations
- [ ] Add async database integration if needed
- [ ] Add Docker containerization
- [ ] Add OpenAPI spec enhancements
- [ ] Add CORS configuration
- [ ] Add health/readiness probes
- [ ] Add graceful shutdown handling

## Conclusion

This architecture prioritizes simplicity and clarity while maintaining correctness. The single-file design makes it easy to understand, deploy, and test within the 45-minute screening constraint. The depth guard and restricted eval provide basic safety, with clear documentation on production improvements.
