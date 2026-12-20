from .core import create_guarded_payment

def create_pydantic_payment_tool(**trusted_config):
    """PydanticAI zero-argument tool; never use model-supplied payment coordinates."""
    from pydantic_ai import Tool
    return Tool(create_guarded_payment(**trusted_config),name="submit_payment")
