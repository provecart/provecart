from .core import create_guarded_payment

def create_crewai_payment_tool(**trusted_config):
    """CrewAI zero-argument tool; each instance handles a single buyer mandate."""
    from crewai.tools import tool
    return tool("submit_payment")(create_guarded_payment(**trusted_config))
