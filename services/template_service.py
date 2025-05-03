import logging
import re

logger = logging.getLogger(__name__)

# Regular expression for finding template variables in {{var_name}} format
VAR_PATTERN = r'\{\{([\w\._-]+)\}\}'


def render_template(template_content, variables=None):
    """
    Renders a template by replacing placeholder variables with actual values.
    
    Args:
        template_content (str): The template text with placeholders like {{name}}
        variables (dict): Dictionary of variable values to insert
        
    Returns:
        str: The rendered text with variables replaced
    """
    if not variables:
        variables = {}
        
    if not template_content:
        return ""
        
    # Find all variables in the template
    found_vars = re.findall(VAR_PATTERN, template_content)
    
    # Initialize the rendered content with the template
    rendered_content = template_content
    
    # Replace each variable with its value from the variables dict
    for var in found_vars:
        var_placeholder = f"{{{{{var}}}}}"
        var_value = variables.get(var, "")
        
        # Convert any non-string values to strings
        if not isinstance(var_value, str):
            var_value = str(var_value) if var_value is not None else ""
            
        rendered_content = rendered_content.replace(var_placeholder, var_value)
        
    return rendered_content


def extract_template_variables(template_content):
    """
    Extract variable placeholders from template content
    
    Args:
        template_content (str): Template text with placeholders like {{name}}
        
    Returns:
        list: List of variable names found in the template
    """
    if not template_content:
        return []
        
    # Find all variables in the template
    found_vars = re.findall(VAR_PATTERN, template_content)
    
    # Return unique variable names
    return list(set(found_vars))
