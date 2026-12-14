def list_published_guides(filters=None):
    raise NotImplementedError


def get_published_guide(slug):
    raise NotImplementedError


def search_guides(q: str):
    """جستجو با PostgreSQL SearchVector."""
    raise NotImplementedError
