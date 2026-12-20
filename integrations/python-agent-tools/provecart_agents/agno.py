from .core import create_guarded_payment

def create_agno_payment_tool(**trusted_config):
    """Agno zero-argument function tool; caching is never enabled."""
    from agno.tools import tool
    return tool(name="submit_payment",strict=True,cache_results=False)(create_guarded_payment(**trusted_config))
