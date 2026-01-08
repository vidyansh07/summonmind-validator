"""
SummonMind Backend Screening Assignment
A lightweight JSON validation service with dynamic schema and rule evaluation.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, List, Optional
import re
import uvicorn

app = FastAPI(title="SummonMind Validator")

# Maximum recursion depth for computed field evaluation
MAX_DEPTH = 5


class ValidationRequest(BaseModel):
    """Request model for the /validate endpoint."""
    schema: Dict[str, Any]
    data: Dict[str, Any]
    rules: Optional[List[Dict[str, Any]]] = []


class ValidationResponse(BaseModel):
    """Response model for successful validation."""
    validatedData: Dict[str, Any]


class ErrorResponse(BaseModel):
    """Response model for validation errors."""
    errors: List[str]


def validate_type(value: Any, expected_type: str) -> bool:
    """
    Validate if a value matches the expected type.
    
    Args:
        value: The value to validate
        expected_type: One of 'string', 'number', 'boolean'
    
    Returns:
        True if type matches, False otherwise
    """
    type_mapping = {
        'string': str,
        'number': (int, float),
        'boolean': bool
    }
    
    expected_python_type = type_mapping.get(expected_type)
    if expected_python_type is None:
        return False
    
    return isinstance(value, expected_python_type)


def resolve_computed_fields(data: Dict[str, Any], depth: int = 0) -> tuple[Dict[str, Any], Optional[str]]:
    """
    Resolve template strings in computed fields (e.g., {{firstName}} {{lastName}}).
    Implements depth guard to prevent infinite recursion.
    
    Args:
        data: The data dictionary containing potential computed fields
        depth: Current recursion depth
    
    Returns:
        Tuple of (resolved_data, error_message)
    """
    if depth >= MAX_DEPTH:
        return {}, "Max evaluation depth reached"
    
    resolved_data = {}
    template_pattern = re.compile(r'\{\{(\w+)\}\}')
    
    for key, value in data.items():
        if isinstance(value, str):
            # Find all template placeholders in the string
            matches = template_pattern.findall(value)
            
            if matches:
                # This is a computed field
                resolved_value = value
                
                for match in matches:
                    # Check if the referenced field exists
                    if match not in data:
                        return {}, f"Referenced field '{match}' not found in data"
                    
                    # Get the referenced field value
                    ref_value = data[match]
                    
                    # If referenced field is also a template, recurse
                    if isinstance(ref_value, str) and template_pattern.search(ref_value):
                        temp_data = {match: ref_value}
                        for k, v in data.items():
                            if k != match:
                                temp_data[k] = v
                        
                        resolved_temp, error = resolve_computed_fields(temp_data, depth + 1)
                        if error:
                            return {}, error
                        ref_value = resolved_temp.get(match, ref_value)
                    
                    # Replace the placeholder with actual value
                    resolved_value = resolved_value.replace(f'{{{{{match}}}}}', str(ref_value))
                
                resolved_data[key] = resolved_value
            else:
                resolved_data[key] = value
        else:
            resolved_data[key] = value
    
    return resolved_data, None


def evaluate_rules(data: Dict[str, Any], rules: List[Dict[str, Any]]) -> List[str]:
    """
    Evaluate declarative rules against the data.
    
    Args:
        data: The validated data
        rules: List of rule dictionaries with 'field', 'condition', and 'message'
    
    Returns:
        List of error messages for failed rules
    
    Note:
        Uses Python's eval() with restricted globals for simplicity.
        In production, consider using a proper expression evaluator like simpleeval.
    """
    errors = []
    
    for rule in rules:
        field = rule.get('field')
        condition = rule.get('condition')
        message = rule.get('message', f"Rule failed for field '{field}'")
        
        if field not in data:
            errors.append(f"Rule references non-existent field '{field}'")
            continue
        
        value = data[field]
        
        try:
            # Create a restricted evaluation context
            # Only allow basic comparisons and the current value
            eval_globals = {
                "__builtins__": {},
                "value": value
            }
            
            # Evaluate the condition
            # WARNING: eval() is used here for screening assignment simplicity
            # Production systems should use a safer alternative like simpleeval
            result = eval(condition, eval_globals)
            
            if not result:
                errors.append(message)
        except Exception as e:
            errors.append(f"Rule evaluation error for field '{field}': {str(e)}")
    
    return errors


@app.post("/validate", response_model=ValidationResponse)
async def validate(request: ValidationRequest):
    """
    Validate JSON data against a dynamic schema and execute declarative rules.
    
    Request Body:
        - schema: Dictionary mapping field names to expected types
        - data: Dictionary containing the data to validate
        - rules: Optional list of rules to evaluate
    
    Returns:
        - validatedData: The validated and resolved data on success
        - errors: List of error messages on failure
    """
    errors = []
    
    # Step 1: Type Validation
    for field, expected_type in request.schema.items():
        if field not in request.data:
            errors.append(f"Missing required field '{field}'")
            continue
        
        value = request.data[field]
        if not validate_type(value, expected_type):
            errors.append(f"Field '{field}' should be of type '{expected_type}'")
    
    if errors:
        raise HTTPException(status_code=400, detail={"errors": errors})
    
    # Step 2: Resolve Computed Fields
    resolved_data, error = resolve_computed_fields(request.data)
    if error:
        raise HTTPException(status_code=400, detail={"error": error})
    
    # Step 3: Evaluate Rules
    if request.rules:
        rule_errors = evaluate_rules(resolved_data, request.rules)
        if rule_errors:
            raise HTTPException(status_code=400, detail={"errors": rule_errors})
    
    return {"validatedData": resolved_data}


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "SummonMind Validator",
        "status": "running",
        "endpoints": ["/validate"]
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
